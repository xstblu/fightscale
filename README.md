# FightScale — Parallel Self-Play & Scaling for Fighting-Game AI

![game](https://img.shields.io/badge/game-Street_Fighter_II-7c3aed)
![engine](https://img.shields.io/badge/engine-stable--retro-2563eb)
![study](https://img.shields.io/badge/study-strong_%2B_weak_scaling-16a34a)
![cluster](https://img.shields.io/badge/cluster-SF_II_29.8x_on_32_MPI_ranks-334155)

> **Training a fighting-game AI by self-play is a parallel-computing problem** — generate a huge number of
> matches, then aggregate the trajectories. FightScale runs that behind *one interface*, so a fast mock
> engine, **Street Fighter II (via stable-retro)**, and a DIAMBRA backend all swap in without touching
> the parallel self-play, aggregation, or scaling code.

![Street Fighter II self-play](results/sf2_demo.gif)

*Street Fighter II: Special Champion Edition driven from Python (stable-retro): Ryu vs M. Bison, both sides
following a scripted policy with special-move inputs (Hadouken, Shoryuken / Psycho Crusher, Scissor Kick); the
scaling runs use a
random policy. The self-play loop reads live health / round / score and logs every match.*

**[Results](#results)** · **[How it works](#how-it-works)** · **[Experiments](#planned-experiments)** · **[Quick start](#quick-start)** · **[What's built](#whats-built)**

![architecture](docs/overview.svg)

### Key results
- **Street Fighter II runs end-to-end through the parallel self-play pipeline** — matches generate
  on the actual game, with live health / win signals, one emulator per process (parallelized across cores).
- On an 8-core laptop, SF II self-play gets **3.0× faster on 4 cores (75% efficiency)**, then saturates at
  ~3× on 8 — the extra cores are slower *efficiency* cores, and the laptop runs also drew on-screen game windows.
- On the **Discovery cluster with MPI (`mpi4py`) across 2 nodes**, headless Street Fighter II scales
  near-ideally: **29.8× on 32 ranks (93% efficiency)**, with weak-scaling efficiency ≥ 0.94 throughout.
- A fast mock engine (strike/throw/block "yomi" core) converges to the **⅓ : ⅓ : ⅓ mixed-strategy
  equilibrium** — a cheap, deterministic backend for CI and for sanity-checking the pipeline.

---

## 1. Problem
Adding workers doesn't make self-play proportionally faster. Self-play (the AlphaZero lineage) plays an
enormous number of matches and then aggregates every trajectory — so cost is dominated by **parallel
match generation**, and as workers are added, startup, load imbalance, and hardware heterogeneity begin
to cap the speedup. A **fighting game** makes the agent side interesting too: it is an
**imperfect-information game with mixed-strategy ("yomi") dynamics** — no dominant action.

**Goal:** build the parallel self-play stack myself and measure how it scales — from one laptop core to
many cores, on a commercial fighting game.

## 2. Methods
- **Environment** — **Street Fighter II: Special Champion Edition** through [stable-retro](https://github.com/Farama-Foundation/stable-retro) (Gym/Gymnasium interface, live `health` / `enemy_health` / `matches_won` state), behind one small interface (`src/fightcore/base_env.py`). A mock strike/throw/block engine and a DIAMBRA backend implement the same interface.
- **Parallel self-play** — many concurrent matches, one process per core (`multiprocessing` locally; **MPI (`mpi4py`)** across nodes on Discovery), generating per-match logs.
- **Aggregation** — reduce the match logs to action statistics, win rates, and an opening book (local `pandas`).
- **Analysis** — **strong & weak scaling** of parallel match generation.

## Why Street Fighter II (and what didn't work)
The first target was **Street Fighter III: 3rd Strike via DIAMBRA Arena**. The engine and the ROM install
and validate locally (`diambra arena check-roms` passes), but DIAMBRA gates every run behind an account,
and its registration / license service was unreachable — so not a single match could actually run. Rather
than depend on an unreliable third-party service, I switched to **stable-retro**, which drives Street
Fighter II locally with no account and the same Gym interface. The DIAMBRA adapter stays
in the repo behind that same interface, so SF III / KOF can swap back in once the service is reachable —
which is the whole point of keeping the backend swappable.

## Results
Parallel self-play on **Street Fighter II**, scaling across cores of an 8-core Apple Silicon laptop
(regenerated from `results/retro_scaling.json`):

![scaling study](results/scaling.png)

Strong scaling reaches **3.0× on 4 workers (75% efficiency)** but **saturates at ~3× on 8**. Two things cap
it: the 4→8 jump adds only the chip's slower *efficiency* cores (the slowest process becomes a straggler),
and these laptop runs each drew an on-screen game window, which competes for the same machine. Weak-scaling
efficiency holds at **0.91 on 2 workers** and falls to **0.39 on 8**. On homogeneous, headless cluster nodes
(below) the same code scales cleanly.

## Multi-node scaling (Discovery / MPI)
The same self-play, distributed with **MPI (`mpi4py`)** across cluster nodes via Slurm — each rank runs its
own headless Street Fighter II emulator. On 2 homogeneous Discovery nodes, **Street Fighter II scales
near-ideally: 29.8× on 32 ranks (93% efficiency)**, and weak-scaling efficiency stays ≥ 0.94 up to 32 ranks:

![MPI scaling on Discovery](results/mpi_scaling.png)

Each emulator is a compute-heavy C++ core and the ranks don't communicate until a final reduce, so the
workload is close to embarrassingly parallel. The pure-Python mock engine (blue) scales less cleanly — 17.8×
on 32 ranks — because each of its matches takes microseconds, so process start-up and single-core turbo on the
1-rank baseline weigh more. Reproduce: `sbatch scripts/discovery_retro_scaling.slurm` (SF II) and
`sbatch scripts/discovery_scaling.slurm` (mock engine).

## How it works
| Level | Unit of parallelism | What it owns |
|---|---|---|
| **MPI ranks** — across nodes (`mpi4py`) | a shard of the match workload | its own self-play batch → local logs |
| **one rank per core** — filling each node | concurrent matches per rank | matches split evenly → zero load imbalance |

stable-retro runs **one emulator per process**, so match generation parallelizes across processes — the
same model the MPI version uses across ranks. Logs are then reduced to stats, win rates, and an opening book.

**Why MPI and not hybrid MPI + OpenMP?** The workload is a large number of *independent* matches, so the
natural unit of parallelism is the **process** (one rank per core), not a shared-memory thread team — and
Python's GIL rules out true OpenMP-style threading for the Python self-play logic anyway. MPI (one rank per
core, across nodes) is the right model here; OpenMP would fit a C-level numeric kernel, which this workload
doesn't have.

## Planned experiments
| Experiment | What it shows |
|---|---|
| Strong scaling — self-play, 1 → N cores | speedup & parallel efficiency; where it leaves the ideal line |
| Weak scaling — fixed matches *per* worker | whether throughput stays flat as work and workers grow together |
| Load imbalance — performance vs efficiency cores | why speedup saturates at 8 on heterogeneous Apple Silicon |
| Local `multiprocessing` vs **MPI** on Discovery | laptop (heterogeneous cores) vs homogeneous cluster — **done: SF II 29.8× on 32 ranks, 2 nodes** |
| Backend swap — mock, **Street Fighter II**, DIAMBRA | the same self-play / aggregation / scaling code runs on all three (env-agnostic) |

## Quick start
**Street Fighter II** (needs a Genesis *Street Fighter II: Special Champion Edition* ROM you own):
```bash
python -m venv retro-venv && source retro-venv/bin/activate
pip install stable-retro imageio
python -m retro.import /path/to/rom_folder      # validates & imports your ROM
python scripts/retro_selfplay.py                # self-play on SF II -> results/retro_logs.jsonl
RETRO_SCALE_WORKERS=1,2,4,8 python scripts/retro_scaling.py   # strong + weak scaling
python scripts/retro_record_vs_gif.py           # Ryu vs M. Bison demo GIF candidates
```
**Cluster (Slurm + MPI)** — build `mpi4py` against the cluster MPI, then submit:
```bash
pip install --no-binary=mpi4py mpi4py stable-retro
sbatch scripts/discovery_retro_scaling.slurm    # Street Fighter II, 1 → 32 ranks
sbatch scripts/discovery_scaling.slurm          # mock engine, 1 → 32 ranks
```
**Mock engine** (no ROM, fast, for CI / the scaling harness):
```bash
pip install -r requirements.txt
make demo        # self-play + aggregation + results/stats.png
make scaling     # strong + weak scaling + results/scaling.png
```

## Architecture — one interface, swappable backends
| Layer | Mock (fast, no ROM) | Street Fighter II — **now** | Further swap |
|---|---|---|---|
| Environment | mock `FightEnv` (`src/fightcore/engine.py`) | **Street Fighter II** via stable-retro (`scripts/retro_*.py`) | **DIAMBRA** SF III / KOF (`src/fightcore/diambra_env.py`) |
| Parallel self-play | `multiprocessing` | `multiprocessing`, 1 emulator/process | **MPI (`mpi4py`)** across nodes — SF II 29.8× on 32 ranks |
| Aggregation | `pandas` | `pandas` | same tables, fed by multi-node runs |

The self-play, aggregation, and scaling code depend only on a small env interface
(`src/fightcore/base_env.py`), so swapping the backend needs **no rewrite** of the downstream stack.

## Layout
```
src/fightcore   mock fighting engine + env interface + DIAMBRA adapter
src/agents      self-play policies (random, yomi frequency-reader)
src/selfplay    single + parallel self-play runners, env/agent factories
src/pipeline    log aggregation -> stats + opening book
src/scaling     strong/weak scaling benchmark
scripts/        retro_selfplay / retro_scaling / retro_record_gif (SF II),
                mpi_retro_scaling + discovery_retro_scaling.slurm (SF II, MPI on Discovery),
                mpi_scaling + discovery_scaling.slurm (mock engine, MPI on Discovery),
                run_demo / run_scaling (mock), diambra_smoke
docs/           proposal, DIAMBRA setup, overview figure
```

## What's built
**Step 1 — mock skeleton.** A strike/throw/block "yomi" engine running the whole loop (self-play →
aggregation → scaling) as a fast, ROM-free backend; the self-play mix converges to the ⅓ equilibrium.

**Step 2 — Street Fighter II.** Integrated via stable-retro behind the same interface: self-play
reads live health / round state and logs every match, parallelized one-emulator-per-process, with a
measured strong & weak scaling study (3.0× on 4 cores, saturating at 8). The DIAMBRA engine and `sfiii3n`
ROM are also installed and validated (`check-roms` ✔) as a further backend.

**Step 3 — multi-node scaling on Discovery.** The self-play runs under **MPI (`mpi4py`)** across 2 cluster
nodes via Slurm, each rank driving its own headless Street Fighter II emulator: **29.8× on 32 ranks (93%
efficiency)** with flat weak scaling. The pure-Python mock engine reaches 17.8× on the same setup.

## Scope & limitations
- The Street Fighter II player is a **random / scripted policy**, not a trained deep net — enough to generate matches at volume and exercise the parallel stack; health and round signals are read live to compute win rates.
- stable-retro is **one emulator per process**, so parallelism is across processes (which matches the MPI model).
- Two scaling studies are included: SF II on an 8-core Apple Silicon laptop, and SF II + the mock engine under MPI on 2 homogeneous Discovery nodes (up to 32 ranks). The laptop runs drew on-screen game windows while the cluster runs are headless, so the laptop-vs-cluster gap is not purely hardware.
- The mock engine is a 3-move abstraction kept as a fast, ROM-free backend for CI and for the scaling harness.

## Tech
`Python` · `stable-retro` · `Street Fighter II (Genesis)` · `Gymnasium` · `MPI (mpi4py)` · `Slurm` · `multiprocessing` · `pandas` · `matplotlib`

## References
- Silver et al., *Mastering the game of Go without human knowledge* (AlphaGo Zero), Nature 2017 — self-play lineage.
- [stable-retro](https://github.com/Farama-Foundation/stable-retro) — Gymnasium environments for classic games (Genesis/SNES/…).
- *FightLadder: A Benchmark for Competitive Multi-Agent RL* (arXiv:2406.02081) — competitive self-play on stable-retro fighting games.
- DIAMBRA Arena — RL environments for Street Fighter III, KOF, etc.
