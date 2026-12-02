"""Strong & weak scaling of parallel self-play on real Street Fighter II.

stable-retro runs one emulator per process, so the process is the unit of
parallelism. Each worker opens its own emulator and plays a batch of matches;
we scale the number of workers and measure wall-clock throughput.

  - strong scaling: fixed TOTAL matches, split across W workers (time should ~1/W)
  - weak scaling:   fixed matches PER worker, W grows (time should stay flat)

Run inside the retro venv, after importing the ROM:
    python scripts/retro_scaling.py
    RETRO_SCALE_WORKERS=1,2,4,8 RETRO_SCALE_PER_WORKER=4 python scripts/retro_scaling.py

Writes results/retro_scaling.json (send it back to regenerate the plot).
"""
import json
import os
import random
import time
from concurrent.futures import ProcessPoolExecutor

import stable_retro as retro

GAME = "StreetFighterIISpecialChampionEdition-Genesis-v0"
ACTIONS = {
    "neutral": [], "left": ["LEFT"], "right": ["RIGHT"], "crouch": ["DOWN"],
    "jump": ["UP"], "lp": ["Y"], "hp": ["Z"], "lk": ["B"], "hk": ["C"],
    "fwd_hp": ["RIGHT", "Z"], "fwd_hk": ["RIGHT", "C"],
}


def _vectors(buttons):
    idx = {b: i for i, b in enumerate(buttons)}
    out = {}
    for name, combo in ACTIONS.items():
        v = [0] * len(buttons)
        for b in combo:
            if b in idx:
                v[idx[b]] = 1
        out[name] = v
    return out


def _play_match(env, vecs, names, max_steps, frameskip, rng):
    env.reset()
    info, done = {}, False
    frames = 0
    for _ in range(max_steps):
        vec = vecs[rng.choice(names)]
        for _ in range(frameskip):
            _, _, term, trunc, info = env.step(vec)
            frames += 1
            if term or trunc:
                done = True
                break
        if done or info.get("matches_won", 0) or info.get("enemy_matches_won", 0):
            break
    return frames


def worker(args):
    wid, n_matches, max_steps, frameskip, seed = args
    env = retro.make(GAME)
    buttons = list(getattr(env.unwrapped, "buttons", []) or env.buttons)
    vecs = _vectors(buttons)
    names = list(vecs.keys())
    rng = random.Random(seed + wid)
    t0 = time.perf_counter()
    frames = 0
    for _ in range(n_matches):
        frames += _play_match(env, vecs, names, max_steps, frameskip, rng)
    env.close()
    return n_matches, frames, time.perf_counter() - t0


def run(workers, per_worker, max_steps, frameskip, seed):
    args = [(w, per_worker, max_steps, frameskip, seed) for w in range(workers)]
    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=workers) as ex:
        res = list(ex.map(worker, args))
    wall = time.perf_counter() - t0
    matches = sum(r[0] for r in res)
    frames = sum(r[1] for r in res)
    return {
        "workers": workers, "matches": matches, "frames": frames,
        "wall_s": round(wall, 3),
        "matches_per_s": round(matches / wall, 3),
        "frames_per_s": round(frames / wall, 1),
    }


def main():
    workers_list = [int(x) for x in os.environ.get("RETRO_SCALE_WORKERS", "1,2,4").split(",")]
    per_worker = int(os.environ.get("RETRO_SCALE_PER_WORKER", "4"))
    max_steps = int(os.environ.get("RETRO_SCALE_MAX_STEPS", "150"))
    frameskip = int(os.environ.get("RETRO_SCALE_FRAMESKIP", "4"))
    seed = int(os.environ.get("RETRO_SCALE_SEED", "0"))

    total = per_worker * max(workers_list)

    print(f"== strong scaling (TOTAL={total} matches, split across workers) ==")
    strong = []
    for w in workers_list:
        res = run(w, total // w, max_steps, frameskip, seed)
        strong.append(res)
        print(" ", res)

    print(f"== weak scaling ({per_worker} matches/worker) ==")
    weak = []
    for w in workers_list:
        res = run(w, per_worker, max_steps, frameskip, seed)
        weak.append(res)
        print(" ", res)

    t1 = strong[0]["wall_s"]
    for r in strong:
        r["speedup"] = round(t1 / r["wall_s"], 3)
        r["efficiency"] = round(r["speedup"] / r["workers"], 3)
    w1 = weak[0]["wall_s"]
    for r in weak:
        r["efficiency"] = round(w1 / r["wall_s"], 3)

    out = {"meta": {"game": GAME, "per_worker": per_worker, "max_steps": max_steps,
                    "frameskip": frameskip, "total_strong": total},
           "strong": strong, "weak": weak}
    os.makedirs("results", exist_ok=True)
    with open("results/retro_scaling.json", "w") as f:
        json.dump(out, f, indent=2)
    print("\nsaved results/retro_scaling.json")
    print("strong speedup:", [r["speedup"] for r in strong])
    print("weak efficiency:", [r["efficiency"] for r in weak])


if __name__ == "__main__":
    main()
