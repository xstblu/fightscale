"""
Run the strong + weak scaling study and save results/scaling.png + results/scaling.json.
Defaults are tuned for an 8-core laptop (e.g. M1 Pro). Override via env vars:
  SCALE_WORKERS=1,2,4,8  SCALE_TOTAL=150000  SCALE_PER_WORKER=40000  SCALE_REPS=2
"""
import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scaling.benchmark import strong_scaling, weak_scaling

WORKERS = [int(x) for x in os.environ.get("SCALE_WORKERS", "1,2,4,8").split(",")]
TOTAL = int(os.environ.get("SCALE_TOTAL", "150000"))
PER_WORKER = int(os.environ.get("SCALE_PER_WORKER", "40000"))
REPS = int(os.environ.get("SCALE_REPS", "2"))

os.makedirs("results", exist_ok=True)
print(f"workers={WORKERS} total={TOTAL} per_worker={PER_WORKER} reps={REPS}")
print("strong scaling..."); strong = strong_scaling(TOTAL, WORKERS, REPS)
print("weak scaling...");   weak   = weak_scaling(PER_WORKER, WORKERS, REPS)
json.dump({"strong": strong, "weak": weak}, open("results/scaling.json", "w"), indent=2)

w = [r["workers"] for r in strong]; sp = [r["speedup"] for r in strong]
fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
ax[0].plot(w, sp, "o-", lw=2, label="measured")
ax[0].plot(w, [x / w[0] for x in w], "k--", alpha=.5, label="ideal")
ax[0].set_xlabel("workers"); ax[0].set_ylabel("speedup")
ax[0].set_title(f"Strong scaling — self-play ({TOTAL:,} matches)"); ax[0].legend(); ax[0].grid(alpha=.3)
ww = [r["workers"] for r in weak]; eff = [r["efficiency"] for r in weak]
ax[1].plot(ww, eff, "s-", color="tab:green", lw=2, label="measured")
ax[1].axhline(1.0, ls="--", color="k", alpha=.5, label="ideal")
ax[1].set_ylim(0, 1.25); ax[1].set_xlabel("workers"); ax[1].set_ylabel("weak-scaling efficiency")
ax[1].set_title(f"Weak scaling — {PER_WORKER:,} matches/worker"); ax[1].legend(); ax[1].grid(alpha=.3)
plt.tight_layout(); plt.savefig("results/scaling.png", dpi=140)
print("saved results/scaling.png")
for r in strong: print(f"  strong w={r['workers']} t={r['seconds']:.3f}s speedup={r['speedup']:.2f} eff={r['efficiency']:.2f}")
for r in weak:   print(f"  weak   w={r['workers']} t={r['seconds']:.3f}s eff={r['efficiency']:.2f}")
