# FightScale — Parallel Self-Play & a Distributed Data Pipeline for Fighting-Game AI

**CSCI 596 Final Project (Option I — Programming) · Individual · Jinxing Lu**

![USC](https://img.shields.io/badge/USC-CSCI_596_Fall_2026-990000)
![game](https://img.shields.io/badge/game-Street_Fighter_II_(real)-7c3aed)
![engine](https://img.shields.io/badge/engine-stable--retro-2563eb)
![strong scaling](https://img.shields.io/badge/parallel-self--play_%2B_scaling-16a34a)
![stack](https://img.shields.io/badge/next-MPI_%7C_OpenMP_%7C_Spark-334155)

> **Training a fighting-game AI by self-play is really a parallel-computing + distributed-data problem** —
> generate a huge number of matches, then aggregate the trajectories at scale. FightScale runs that
> stack behind *one interface*, so a fast mock engine, **real Street Fighter II (via stable-retro)**, and
> a DIAMBRA backend all swap in without touching the downstream self-play, pipeline, or scaling code.

![Street Fighter II self-play](results/sf2_demo.gif)

*Real Street Fighter II: Special Champion Edition running headless from Python (stable-retro); the
self-play loop reads live health / round / score and logs every match.*

**[Results](#results)** · **[How it works](#how-it-works)** · **[Experiments](#planned-experiments)** · **[Quick start](#quick-start)** · **[Milestones](#milestones)**

![architecture](docs/overview.svg)

### Key results
- **Real Street Fighter II runs end-to-end through the parallel self-play pipeline** — matches generate
  on the actual game, with live health / win signals, one emulator per process (parallelized across cores).
- Parallel self-play on real Street Fighter II: **3.0× speedup on 4 cores (75% efficiency)**, then
  saturating at ~3× on 8 — a textbook heterogeneous-core straggler effect (Apple Silicon's 4 performance
  + 4 efficiency cores).
- A fast mock engine (strike/throw/block "yomi" core) converges to the **⅓ : ⅓ : ⅓ mixed-strategy
  equilibrium** — a cheap, deterministic backend for CI and for sanity-checking the pipeline.

---

## 1. Problem
Adding workers doesn't make self-play proportionally faster. Self-play (the AlphaZero lineage) plays an
enormous number of matches and then aggregates every trajectory — so cost is dominated by **parallel
match generation** and a **distributed group-by** over the logs, and as workers are added, communication
and the aggregation shuffle begin to dominate. A **fighting game** makes the agent side interesting too:
it is an **imperfect-information game with mixed-strategy ("yomi") dynamics** — no dominant action.

**Goal:** build the self-play + data stack myself and measure how both stages scale — from one laptop
core to many cores, on a real commercial fighting game.

## 2. Methods
- **Environment** — **Street Fighter II: Special Champion Edition** through [stable-retro](https://github.com/Farama-Foundation/stable-retro) (Gym/Gymnasium interface, live `health` / `enemy_health` / `matches_won` state), behind one small interface (`src/fightcore/base_env.py`). A mock strike/throw/block engine and a DIAMBRA backend implement the same interface.
- **Parallel self-play** — many concurrent matches, one emulator per process (`multiprocessing` now → **MPI + OpenMP** on Discovery), generating per-match logs.
- **Data pipeline** — aggregate logs into action statistics, win rates, and an opening book (`pandas` now → **Apache Spark + Delta Lake**).
- **Analysis** — **strong & weak scaling** of both stages.

## Results
Parallel self-play on **real Street Fighter II**, scaling across cores of an 8-core Apple Silicon laptop
(regenerated from `results/retro_scaling.json`):

![scaling study](results/scaling.png)

Strong scaling reaches **3.0× on 4 workers (75% efficiency)** but **saturates at ~3× on 8** — the 4→8 jump
adds only the chip's slower *efficiency* cores, so the slowest process (a straggler) caps the speedup. Weak
scaling tells the same story: efficiency holds at **0.91 on 2 workers** and falls to **0.39 on 8**. This
load-imbalance / heterogeneous-core effect is exactly what the multi-node **MPI + Spark** version is built
to study at larger scale, where the aggregation shuffle becomes the next bottleneck.

## How it works
| Level | Unit of parallelism | What it owns |
|---|---|---|
| **MPI** — ranks across nodes | a shard of the match workload | its own self-play batch → local logs |
| **OpenMP** — threads per rank | concurrent matches inside a rank | fills a rank's batch |
| **Spark** — executors | a partition of the log set | distributed group-by → stats, win rates, opening book |

stable-retro runs **one emulator per process**, so match generation parallelizes across processes — the
same model the MPI version uses across ranks.

## Planned experiments
| Experiment | What it shows |
|---|---|
| Strong scaling — self-play, 1 → N cores | speedup & parallel efficiency; where it leaves the ideal line |
| Weak scaling — fixed matches *per* worker | whether throughput stays flat as work and workers grow together |
| Pipeline: `pandas` vs **Spark** on identical logs | when a distributed group-by (shuffle) beats single-node aggregation |
| Local `multiprocessing` vs **MPI + OpenMP** on Discovery | process vs hybrid parallelism, and the cost of crossing nodes |
| Backend swap — mock vs **Street Fighter II** vs DIAMBRA | that the self-play / pipeline / scaling stack is env-agnostic |

## Quick start
**Real Street Fighter II** (needs a Genesis *Street Fighter II: Special Champion Edition* ROM you own):
```bash
python -m venv retro-venv && source retro-venv/bin/activate
pip install stable-retro imageio
python -m retro.import /path/to/rom_folder      # validates & imports your ROM
python scripts/retro_selfplay.py                # self-play on real SF II -> results/retro_logs.jsonl
RETRO_SCALE_WORKERS=1,2,4,8 python scripts/retro_scaling.py   # strong + weak scaling
python scripts/retro_record_gif.py              # records results/sf2_demo.gif
```
**Mock engine** (no ROM, fast, for CI / the scaling harness):
```bash
pip install -r requirements.txt
make demo        # self-play + aggregation + results/stats.png
make scaling     # strong + weak scaling + results/scaling.png
```

## Architecture — one interface, swappable backends
| Layer | Mock (fast, no ROM) | Real game — **now** | Further swap |
|---|---|---|---|
| Environment | mock `FightEnv` (`src/fightcore/engine.py`) | **Street Fighter II** via stable-retro (`scripts/retro_*.py`) | **DIAMBRA** SF III / KOF (`src/fightcore/diambra_env.py`) |
| Parallel self-play | `multiprocessing` | `multiprocessing`, 1 emulator/process | **MPI + OpenMP** on Discovery |
| Data pipeline | `pandas` | `pandas` | **Spark + Delta Lake** |

The self-play, pipeline, and scaling code depend only on a small env interface
(`src/fightcore/base_env.py`), so swapping the backend needs **no rewrite** of the downstream stack.

## Layout
```
src/fightcore   mock fighting engine + env interface + DIAMBRA adapter
src/agents      self-play policies (random, yomi frequency-reader)
src/selfplay    single + parallel self-play runners, env/agent factories
src/pipeline    log aggregation -> stats + opening book
src/scaling     strong/weak scaling benchmark
scripts/        retro_selfplay / retro_scaling / retro_record_gif (real SF II),
                run_demo / run_scaling (mock), diambra_smoke
docs/           proposal, 1-min presentation outline, DIAMBRA setup, overview figure
```

## Milestones
- **Nov 28** — mock skeleton (engine → parallel self-play → pipeline → scaling) runs locally ✔
- **Dec 1** — **real Street Fighter II integrated via stable-retro**: self-play reads live health / round state and logs matches, parallelized across cores; repo live on GitHub. DIAMBRA engine + `sfiii3n` ROM also installed and validated (`check-roms` ✔) for the SF III / KOF path ✔
- **Dec 2** — 1-minute in-class presentation
- **Dec 11** — final: MPI + OpenMP on Discovery, Spark + Delta pipeline, multi-node scaling

## Scope & limitations
- The Street Fighter II player is a **random / scripted policy**, not a trained deep net — enough to generate matches at volume and exercise the parallel + data stack; health and round signals are read live to compute win rates.
- stable-retro is **one emulator per process**, so parallelism is across processes (which matches the MPI model).
- The scaling figure is real Street Fighter II self-play on an 8-core Apple Silicon laptop; the multi-node MPI + Spark sweep on Discovery is the Dec 11 target.
- The mock engine is a 3-move abstraction kept as a fast, ROM-free backend for CI and for the scaling harness.

## Tech
`stable-retro` · `Street Fighter II` · `MPI` · `OpenMP` · `Apache Spark` · `Delta Lake` · `DIAMBRA Arena` · `Python`

## References
- Silver et al., *Mastering the game of Go without human knowledge* (AlphaGo Zero), Nature 2017 — self-play lineage.
- [stable-retro](https://github.com/Farama-Foundation/stable-retro) — Gymnasium environments for classic games (Genesis/SNES/…).
- *FightLadder: A Benchmark for Competitive Multi-Agent RL* (arXiv:2406.02081) — competitive self-play on stable-retro fighting games.
- DIAMBRA Arena — RL environments for Street Fighter III, KOF, etc.
- Apache Spark & Delta Lake documentation — distributed aggregation and the Delta table format.
