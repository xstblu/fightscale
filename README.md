# FightScale — Parallel Self-Play for Fighting-Game AI

![game](https://img.shields.io/badge/game-Street_Fighter_II-7c3aed)
![engine](https://img.shields.io/badge/engine-stable--retro-2563eb)
![cluster](https://img.shields.io/badge/cluster-29.8x_on_32_MPI_ranks-334155)

FightScale runs fighting-game matches in parallel for **AI self-play**, where an agent learns by playing
against itself. It uses **Street Fighter II** to measure how fast matches can be generated, from a laptop
up to a computing cluster.

![Street Fighter II self-play](results/sf2_demo.gif)

*Street Fighter II driven from Python (stable-retro). In this clip Ryu follows a scripted policy with real
special-move inputs; the scaling runs use a random policy.*

## Key results

| Setup | Speedup | Parallel efficiency |
|---|---|---|
| Laptop, 4 cores (Apple Silicon) | **3.0×** | 75% |
| Laptop, 8 cores | 3.0× (levels off) | 37% |
| Discovery cluster, 32 MPI ranks on 2 nodes | **29.8×** | **93%** |

## How it works

![architecture](docs/overview.svg)

- Each worker (a process on the laptop, an MPI rank on the cluster) runs **its own Street Fighter II
  emulator** and plays matches independently.
- Matches are split evenly across workers. Each match is logged (health, winner, moves used), and the logs
  are summarized into win rates and move statistics.
- The game sits behind **one small interface**, so the same code also runs a simple **mock engine** (a
  3-move strike / block / throw game that needs no ROM) and has an adapter for **DIAMBRA** (Street Fighter III, KOF).

**Why MPI and not OpenMP?** Every match is independent, so processes are the natural unit of parallelism.
Python's GIL also prevents real multithreading for this code. OpenMP fits C-level number crunching, which this
workload doesn't have.

## Scaling results

### Laptop (8-core Apple Silicon)

![laptop scaling](results/scaling.png)

Speedup reaches **3.0× on 4 cores, then levels off**. The other 4 cores are slower *efficiency* cores, so the
slowest worker holds everyone back, and each laptop run also drew an on-screen game window.

### Multi-node cluster (Discovery, MPI)

![cluster scaling](results/mpi_scaling.png)

With MPI across 2 nodes, **Street Fighter II reaches 29.8× on 32 ranks (93% efficiency)**, an almost linear
speedup, and weak scaling stays flat. The emulator is compute-heavy and matches run independently, so very
little time is lost. The mock engine (blue) scales less well (17.8×): its matches take microseconds, so
start-up costs weigh more.

## Why Street Fighter II

The first plan was **Street Fighter III via DIAMBRA Arena**. The engine and ROM installed fine, but DIAMBRA
requires an online account and its sign-up service was down, so no match could run. I switched to
**stable-retro**, which runs Street Fighter II locally with no account. The DIAMBRA adapter is still in the
repo, so it can be swapped back in later.

## Quick start

**Laptop — Street Fighter II** (needs a Genesis *Street Fighter II: Special Champion Edition* ROM you own):
```bash
pip install stable-retro imageio
python -m retro.import /path/to/rom_folder
python scripts/retro_selfplay.py                              # play matches, log results
RETRO_SCALE_WORKERS=1,2,4,8 python scripts/retro_scaling.py   # laptop scaling study
```

**Cluster — Slurm + MPI** (build `mpi4py` against the cluster's MPI):
```bash
pip install --no-binary=mpi4py mpi4py stable-retro
sbatch scripts/discovery_retro_scaling.slurm    # Street Fighter II, 1 → 32 ranks
sbatch scripts/discovery_scaling.slurm          # mock engine, 1 → 32 ranks
```

**Mock engine** (no ROM needed):
```bash
pip install -r requirements.txt
make demo
```

## Project structure
```
src/fightcore   game interface, mock engine, DIAMBRA adapter
src/agents      self-play policies
src/selfplay    single and parallel match runners
src/pipeline    log summaries (win rates, move statistics)
scripts/        Street Fighter II runs, MPI scaling, Slurm jobs, GIF recording
results/        scaling data and figures
```

## Limitations & future work
- Players use a random policy (scripted for the GIF clip). No neural network is trained yet.
- Laptop runs drew a game window per process while cluster runs were headless, so the laptop-vs-cluster gap
  is not purely about hardware.
- Each configuration was measured once. Repeated runs would give error bars.
- Next steps: trained agents, more nodes, and the DIAMBRA backend once its service is available.

## References
- Silver et al., *Mastering the game of Go without human knowledge*, Nature 2017.
- [stable-retro](https://github.com/Farama-Foundation/stable-retro): classic games as Python environments.
- *FightLadder: A Benchmark for Competitive Multi-Agent RL*, arXiv:2406.02081.
- [DIAMBRA Arena](https://github.com/diambra/arena): fighting-game environments.
