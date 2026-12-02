#!/usr/bin/env python
"""MPI strong/weak scaling of Street Fighter II self-play (stable-retro + mpi4py).

stable-retro allows one emulator per process, which maps 1:1 onto MPI ranks:
each rank opens its own headless SF II emulator and plays a batch of matches.
We scale the number of ranks (`srun -n N`) and measure wall-clock throughput.
Emulator start-up is timed separately from match play.

  srun -n 8 python scripts/mpi_retro_scaling.py --total 128 --mode strong --out results/mpi_retro_scaling.jsonl
  srun -n 8 python scripts/mpi_retro_scaling.py --per-rank 4 --mode weak  --out results/mpi_retro_scaling.jsonl
"""
import argparse
import json
import os
import random

os.environ.setdefault("PYGLET_HEADLESS", "true")  # compute nodes have no display

import stable_retro as retro  # noqa: E402
from mpi4py import MPI  # noqa: E402

GAME = "StreetFighterIISpecialChampionEdition-Genesis-v0"
ACTIONS = {
    "neutral": [], "left": ["LEFT"], "right": ["RIGHT"], "crouch": ["DOWN"],
    "jump": ["UP"], "lp": ["Y"], "hp": ["Z"], "lk": ["B"], "hk": ["C"],
    "fwd_hp": ["RIGHT", "Z"], "fwd_hk": ["RIGHT", "C"],
}


def make_env():
    """Headless emulator (no window)."""
    try:
        return retro.make(GAME, render_mode=None)
    except TypeError:
        return retro.make(GAME)


def vectors(buttons):
    idx = {b: i for i, b in enumerate(buttons)}
    out = {}
    for name, combo in ACTIONS.items():
        v = [0] * len(buttons)
        for b in combo:
            if b in idx:
                v[idx[b]] = 1
        out[name] = v
    return out


def play_match(env, vecs, names, max_steps, frameskip, rng):
    env.reset()
    info, frames = {}, 0
    for _ in range(max_steps):
        vec = vecs[rng.choice(names)]
        done = False
        for _ in range(frameskip):
            _, _, term, trunc, info = env.step(vec)
            frames += 1
            if term or trunc:
                done = True
                break
        if done or info.get("matches_won", 0) or info.get("enemy_matches_won", 0):
            break
    return frames


def main():
    comm = MPI.COMM_WORLD
    rank, size = comm.Get_rank(), comm.Get_size()

    ap = argparse.ArgumentParser()
    ap.add_argument("--per-rank", type=int, default=0)
    ap.add_argument("--total", type=int, default=0)
    ap.add_argument("--mode", default="weak")
    ap.add_argument("--max-steps", type=int, default=150)
    ap.add_argument("--frameskip", type=int, default=4)
    ap.add_argument("--out", default="results/mpi_retro_scaling.jsonl")
    args = ap.parse_args()

    if args.total:
        base, rem = divmod(args.total, size)
        my_matches = base + (1 if rank < rem else 0)
        total_matches = args.total
    else:
        my_matches = args.per_rank
        total_matches = args.per_rank * size

    # emulator start-up (timed separately)
    comm.Barrier()
    t_init = MPI.Wtime()
    env = make_env()
    buttons = list(getattr(env.unwrapped, "buttons", []) or env.buttons)
    vecs = vectors(buttons)
    names = list(vecs.keys())
    rng = random.Random(1000 + rank)
    comm.Barrier()
    init_s = MPI.Wtime() - t_init

    # match play
    t0 = MPI.Wtime()
    my_frames = 0
    for _ in range(my_matches):
        my_frames += play_match(env, vecs, names, args.max_steps, args.frameskip, rng)
    comm.Barrier()
    wall = MPI.Wtime() - t0
    env.close()

    total_frames = comm.reduce(my_frames, op=MPI.SUM, root=0)
    if rank == 0:
        rec = {
            "game": "SF2", "ranks": size, "mode": args.mode,
            "total_matches": total_matches, "total_frames": total_frames,
            "init_s": round(init_s, 3), "wall_s": round(wall, 3),
            "matches_per_s": round(total_matches / wall, 3),
            "frames_per_s": round(total_frames / wall, 1),
        }
        if os.path.dirname(args.out):
            os.makedirs(os.path.dirname(args.out), exist_ok=True)
        with open(args.out, "a") as f:
            f.write(json.dumps(rec) + "\n")
        print("RESULT", json.dumps(rec), flush=True)


if __name__ == "__main__":
    main()
