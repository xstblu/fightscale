"""One-command demo: parallel self-play -> aggregate -> print stats + save a figure."""
import sys, os, tempfile, shutil
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from selfplay.parallel import run_parallel
from pipeline.aggregate import summarize

N_MATCHES = int(os.environ.get("DEMO_MATCHES", "20000"))
N_WORKERS = int(os.environ.get("DEMO_WORKERS", "4"))

d = tempfile.mkdtemp()
try:
    secs = run_parallel(N_MATCHES, N_WORKERS, d)
    print(f"played {N_MATCHES:,} self-play matches on {N_WORKERS} workers in {secs:.2f}s")
    r = summarize(d)
    print("\n-- action frequencies (should approach 1/3 each = mixed-strategy equilibrium) --")
    print(r["freq"].to_string(index=False))
    print("\n-- opening book (p0 first move -> win rate) --")
    print(r["book"].to_string(index=False))

    os.makedirs("results", exist_ok=True)
    fig, ax = plt.subplots(1, 2, figsize=(10, 4))
    ax[0].bar(r["freq"]["action"], r["freq"]["frequency"], color="tab:blue")
    ax[0].axhline(1/3, ls="--", color="k", alpha=.6, label="equilibrium 1/3")
    ax[0].set_title("Self-play action mix"); ax[0].set_ylabel("frequency"); ax[0].legend()
    ax[1].bar(r["book"]["action"], r["book"]["win_rate"], color="tab:orange")
    ax[1].axhline(0.5, ls="--", color="k", alpha=.6); ax[1].set_ylim(0, 1)
    ax[1].set_title("Opening book: first move win rate"); ax[1].set_ylabel("win rate")
    plt.tight_layout(); plt.savefig("results/stats.png", dpi=140)
    print("\nsaved results/stats.png")
finally:
    shutil.rmtree(d, ignore_errors=True)
