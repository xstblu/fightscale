#!/usr/bin/env python
"""MPI strong/weak scaling of mock self-play across ranks (mpi4py).

Each MPI rank runs a batch of mock "yomi" self-play matches — the SAME engine
and agents as the local study (`src/fightcore`, `src/selfplay`) — and we scale
the number of ranks (`srun -n N`) and measure wall-clock throughput. One JSON
result line is appended to --out per run, so a Slurm sweep over N builds the
strong/weak scaling curve.

  srun -n 8 python scripts/mpi_scaling.py --per-rank 16000 --mode weak   --out results/mpi_scaling.jsonl
  srun -n 8 python scripts/mpi_scaling.py --total   128000 --mode strong --out results/mpi_scaling.jsonl
"""
import argparse
import json
import os
import sys

# reuse the repo's real mock engine + self-play
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
from selfplay.factories import make_mock_env, make_selfplay_agents  # noqa: E402
from selfplay.play import play_match  # noqa: E402

from mpi4py import MPI  # noqa: E402


def run_local(n_matches, base_seed):
    """Play n_matches of mock self-play; return total turns (work done)."""
    env = make_mock_env()
    turns = 0
    for i in range(n_matches):
        rec = play_match(env, make_selfplay_agents, seed=base_seed + i)
        turns += rec["n_turns"]
    return turns


def main():
    comm = MPI.COMM_WORLD
    rank, size = comm.Get_rank(), comm.Get_size()

    ap = argparse.ArgumentParser()
    ap.add_argument("--per-rank", type=int, default=0, help="matches per rank (weak scaling)")
    ap.add_argument("--total", type=int, default=0, help="total matches split across ranks (strong)")
    ap.add_argument("--mode", default="weak")
    ap.add_argument("--out", default="results/mpi_scaling.jsonl")
    args = ap.parse_args()

    if args.total:  # strong: split the fixed total across ranks
        base, rem = divmod(args.total, size)
        my_matches = base + (1 if rank < rem else 0)
        total_matches = args.total
    else:           # weak: each rank does the same fixed amount
        my_matches = args.per_rank
        total_matches = args.per_rank * size

    base_seed = rank * 100003
    comm.Barrier()
    t0 = MPI.Wtime()
    my_turns = run_local(my_matches, base_seed)
    comm.Barrier()
    wall = MPI.Wtime() - t0

    total_turns = comm.reduce(my_turns, op=MPI.SUM, root=0)
    max_local = comm.reduce(my_matches, op=MPI.MAX, root=0)
    min_local = comm.reduce(my_matches, op=MPI.MIN, root=0)

    if rank == 0:
        rec = {
            "ranks": size,
            "mode": args.mode,
            "total_matches": total_matches,
            "total_turns": total_turns,
            "wall_s": round(wall, 4),
            "matches_per_s": round(total_matches / wall, 2),
            "turns_per_s": round(total_turns / wall, 1),
            "imbalance": max_local - min_local,
        }
        if os.path.dirname(args.out):
            os.makedirs(os.path.dirname(args.out), exist_ok=True)
        with open(args.out, "a") as f:
            f.write(json.dumps(rec) + "\n")
        print("RESULT", json.dumps(rec))


if __name__ == "__main__":
    main()
