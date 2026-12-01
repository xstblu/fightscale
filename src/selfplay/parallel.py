"""
Parallel self-play with multiprocessing — the LOCAL placeholder for MPI+OpenMP.
Each worker plays a shard of the matches and writes its own log file.
Same idea as launching N MPI ranks, each running many DIAMBRA instances.
"""
from __future__ import annotations
import os, time
from concurrent.futures import ProcessPoolExecutor
from selfplay.play import run_batch
from selfplay.factories import make_mock_env, make_selfplay_agents


def _worker(args):
    wid, n_matches, out_dir, base_seed = args
    out = os.path.join(out_dir, f"shard_{wid:03d}.jsonl")
    return run_batch(make_mock_env, make_selfplay_agents, n_matches, out, base_seed)


def run_parallel(total_matches: int, n_workers: int, out_dir: str):
    """Split total_matches across n_workers processes. Returns wall-clock seconds."""
    os.makedirs(out_dir, exist_ok=True)
    per = total_matches // n_workers
    rem = total_matches - per * n_workers
    tasks = []
    seed = 0
    for w in range(n_workers):
        m = per + (1 if w < rem else 0)
        tasks.append((w, m, out_dir, seed))
        seed += m
    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=n_workers) as ex:
        list(ex.map(_worker, tasks))
    return time.perf_counter() - t0
