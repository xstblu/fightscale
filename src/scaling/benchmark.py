"""
Scaling study of parallel self-play — the project's core measurement.
Strong scaling: fixed total work, vary workers -> speedup & efficiency.
Weak scaling:   fixed work-per-worker, grow total with workers -> efficiency.
This is the LOCAL mock-engine version; the same harness drives the MPI+OpenMP
+ DIAMBRA version on the cluster.
"""
from __future__ import annotations
import os, tempfile, shutil, json
from selfplay.parallel import run_parallel


def strong_scaling(total_matches, worker_counts, reps=3):
    out = []
    for w in worker_counts:
        best = min(_time_run(total_matches, w) for _ in range(reps))
        out.append({"workers": w, "seconds": best})
    t1 = next(r["seconds"] for r in out if r["workers"] == worker_counts[0])
    base_w = worker_counts[0]
    for r in out:
        r["speedup"] = (t1 * base_w) / r["seconds"] * (1 / base_w) if base_w != 1 else t1 / r["seconds"]
        r["speedup"] = t1 / r["seconds"]
        r["efficiency"] = r["speedup"] / (r["workers"] / base_w)
        r["throughput"] = total_matches / r["seconds"]
    return out


def weak_scaling(matches_per_worker, worker_counts, reps=3):
    out = []
    for w in worker_counts:
        total = matches_per_worker * w
        best = min(_time_run(total, w) for _ in range(reps))
        out.append({"workers": w, "total_matches": total, "seconds": best,
                    "throughput": total / best})
    t1 = out[0]["seconds"]
    for r in out:
        r["efficiency"] = t1 / r["seconds"]   # ideal weak scaling: time constant
    return out


def _time_run(total_matches, workers):
    d = tempfile.mkdtemp()
    try:
        return run_parallel(total_matches, workers, d)
    finally:
        shutil.rmtree(d, ignore_errors=True)
