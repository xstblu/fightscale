# FightScale — Parallel Self-Play & a Distributed Data Pipeline for Fighting-Game AI

**CSCI 596 Final Project (Option I — Programming) · Individual · Jinxing Lu**

![USC](https://img.shields.io/badge/USC-CSCI_596_Fall_2026-990000)
![strong scaling](https://img.shields.io/badge/strong_scaling-1.85x_@2_(93%25)-2563eb)
![weak scaling](https://img.shields.io/badge/weak_scaling-efficiency_~1.0-16a34a)
![stack](https://img.shields.io/badge/stack-MPI_%7C_OpenMP_%7C_Spark_%7C_Delta-334155)
![env](https://img.shields.io/badge/env-DIAMBRA_SF_III-7c3aed)

> **Training a fighting-game AI by self-play is really a parallel-computing + distributed-data problem** —
> generate a huge number of matches, then aggregate the trajectories at scale. FightScale builds that
> stack behind *one interface*, so a mock engine, real **Street Fighter III (DIAMBRA)**, and a
> **Spark/Delta** pipeline all swap in without touching the downstream code.

**[Results](#3-early-results-runnable-now)** · **[Planned experiments](#4-planned-experiments)** · **[Architecture](#architecture--one-interface-swappable-components)** · **[Quick start](#quick-start)** · **[Milestones](#milestones)**

![overview](docs/overview.svg)

> **Status: working skeleton.** A local, runnable end-to-end slice (mock engine → parallel self-play →
> pipeline → scaling study) runs today. DIAMBRA SF III and Spark/Databricks plug into the same
> interfaces and are being wired in before the Dec 11 deadline.

### Key results (reproducible now)
- **Parallel self-play: 1.85× speedup on 2 workers → 93% parallel efficiency; near-ideal weak scaling (efficiency ≈ 1.0).**
- Self-play converges to the **⅓ : ⅓ : ⅓ mixed-strategy equilibrium** of the strike/throw/block triangle — the toy agents *learn* randomized, strategic play rather than a single dominant move.

---

## 1. Problem
Adding workers doesn't make self-play proportionally faster. Self-play (the AlphaZero lineage) plays an
enormous number of matches and then aggregates every trajectory — so the cost is dominated by **parallel
match generation** and a **distributed group-by** over the logs, and as you add workers, communication
and the aggregation shuffle start to dominate. A **fighting game** makes the agent side interesting too:
it is an **imperfect-information game with mixed-strategy ("yomi") dynamics** — no dominant action — so
self-play has to learn *randomized* strategic play.

**Goal:** build the self-play + data stack myself and measure how both stages scale, from one laptop core
to many cores on Discovery.

## 2. Methods
- **Environment** — a clean, extensible fighting engine with a real strike/throw/block **rock-paper-scissors core** (`src/fightcore`), interchangeable with **Street Fighter III: 3rd Strike via DIAMBRA** behind one interface (`src/fightcore/base_env.py`).
- **Parallel self-play** — many concurrent matches (`multiprocessing` now → **MPI + OpenMP** on Discovery) generating trajectory logs.
- **Data pipeline** — aggregate logs into action statistics + an **opening book** (`pandas` now → **Apache Spark + Delta Lake**).
- **Analysis** — **strong & weak scaling** of both stages, and where each departs from ideal.

## 3. Early results (runnable now)
**Scaling** (figure at top): strong scaling gives **1.85× on 2 workers (93% efficiency)**; weak scaling
holds **efficiency ≈ 1.0**. Self-play is near-embarrassingly-parallel until the aggregation shuffle
becomes the bottleneck — which is exactly what the Spark / multi-node version is built to stress.

**Strategy** — the self-play action mix converges toward the **1/3 mixed-strategy equilibrium** of the
strike/throw/block triangle, with per-opening win rates:

![self-play stats](results/stats.png)

*Regenerate: `make demo` (stats) · `make scaling` (scaling curve). The scaling figure is a 2-core
sample; on an 8-core laptop the curve extends to 8 workers, and the headline 1→16 curve comes from Discovery.*

## 4. Planned experiments
Each row is a designed measurement, in the spirit of a scaling study:

| Experiment | What it shows |
|---|---|
| Strong scaling — self-play, 1 → 16 workers | speedup & parallel efficiency; where it leaves the ideal line |
| Weak scaling — fixed matches *per* worker | whether throughput stays flat as work and workers grow together |
| Pipeline: `pandas` vs **Spark** on identical logs | when a distributed group-by (shuffle) beats single-node aggregation |
| Local `multiprocessing` vs **MPI + OpenMP** on Discovery | process vs hybrid parallelism, and the cost of crossing nodes |
| Agent quality — random vs frequency ("yomi") self-play | that parallel self-play yields the ⅓ equilibrium, not noise |
| *(stretch)* GPU batch inference for the policy | the throughput ceiling once the model becomes the bottleneck |

## How the parallelism maps
| Level | Unit of parallelism | What it owns |
|---|---|---|
| **MPI** — ranks across nodes | a shard of the match workload | its own self-play batch → local logs |
| **OpenMP** — threads per rank | concurrent matches inside a rank | fills a rank's batch without spawning processes |
| **Spark** — executors | a partition of the log set | distributed group-by → action stats + opening book |

## Quick start
```bash
pip install -r requirements.txt
make demo        # self-play + aggregation + results/stats.png
make scaling     # strong + weak scaling study + results/scaling.png
```
Tune scaling for your machine:
```bash
SCALE_WORKERS=1,2,4,8 SCALE_TOTAL=150000 SCALE_PER_WORKER=40000 python3 scripts/run_scaling.py
```

## Architecture — one interface, swappable components
| Layer | Skeleton (runs now, local) | Full version (→ Dec 11) |
|---|---|---|
| Environment | mock `FightEnv` (`src/fightcore/engine.py`) | **DIAMBRA SF3.3** (`src/fightcore/diambra_env.py`) |
| Parallel self-play | `multiprocessing` (`src/selfplay/parallel.py`) | **MPI + OpenMP** on Discovery |
| Data pipeline | `pandas` (`src/pipeline/aggregate.py`) | **Spark + Delta Lake** |
| Scaling study | local cores (`src/scaling`) | multi-node cluster |

The self-play, pipeline, and scaling code depend only on a small env interface
(`src/fightcore/base_env.py`), so swapping in DIAMBRA or Spark needs **no rewrite** of the downstream
stack — see `docs/diambra_setup.md`.

## Layout
```
src/fightcore   fighting engine + env interface + DIAMBRA adapter
src/agents      self-play policies (random, yomi frequency-reader)
src/selfplay    single + parallel self-play runners, env/agent factories
src/pipeline    log aggregation -> stats + opening book
src/scaling     strong/weak scaling benchmark
scripts/        run_demo.py, run_scaling.py
docs/           proposal, 1-min presentation outline, DIAMBRA setup, overview figure
```

## Milestones
- **Nov 28** — working skeleton (mock engine → parallel self-play → pipeline → scaling) runs locally ✔
- **Dec 1** — skeleton live on GitHub; **DIAMBRA engine installed and `sfiii3n` ROM validated** (`diambra arena check-roms` ✔, sha256 `7239b5eb…`); env adapter scaffolded — real SF III activates via a one-line swap in `src/selfplay/factories.py` once the DIAMBRA runtime is reachable ✔
- **Dec 2** — 1-minute in-class presentation
- **Dec 11** — final: MPI + OpenMP on Discovery, Spark + Delta pipeline, multi-node scaling

## Scope & limitations
- The mock engine is a 3-move **yomi abstraction**, not a frame-accurate fighting game; it exists to make the parallel + data stack runnable and testable end-to-end. Real SF III swaps in behind the same interface.
- The headline scaling numbers above are a **2-core local sample**; the full 1 → 16 curves come from Discovery.
- The "yomi" agents are frequency-reading best-responders, not a trained deep policy — enough to produce the equilibrium and to exercise the pipeline at volume.

## Tech
`MPI` · `OpenMP` · `Apache Spark` · `Delta Lake` · `DIAMBRA Arena` · `Python` · `Slurm`

## References
- Silver et al., *Mastering the game of Go without human knowledge* (AlphaGo Zero), Nature 2017 — self-play lineage.
- DIAMBRA Arena — reinforcement-learning environments for fighting games (Street Fighter III: 3rd Strike).
- Apache Spark & Delta Lake documentation — distributed aggregation and the Delta table format.
- CSCI 596 assignment handout & USC CARC Discovery user guide — MPI/OpenMP on the cluster.
