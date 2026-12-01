# DIAMBRA Street Fighter III — setup on your Mac (M1)

> One-time setup so real SF3.3 plugs into the pipeline. ~30–60 min.

## 1. Docker Desktop
Install and **launch** Docker Desktop (DIAMBRA runs the game in a container).
Apple Silicon: enable Rosetta/amd64 emulation if prompted.

## 2. DIAMBRA packages + account
```bash
pip install diambra-arena diambra
```
Register a free account at https://diambra.ai (needed to pull the engine image).

## 3. The ROM (sfiii3n)
```bash
diambra arena list-roms           # shows the search keyword + expected file + sha256
# -> find the 'sfiii3n' ROM on the web (you source it yourself), put it in a folder:
mkdir -p ~/roms && mv /path/to/sfiii3n.zip ~/roms/
diambra arena check-roms ~/roms/sfiii3n.zip    # must validate the sha256
export DIAMBRAROMSPATH=~/roms
```

## 4. Smoke test one instance
```bash
# from the repo root
python3 -c "from src.fightcore.diambra_env import DiambraEnv; e=DiambraEnv(); o=e.reset(); print('ok', e.n_actions)"
```
Fix any line marked `[VERIFY]` in `src/fightcore/diambra_env.py` against your
installed diambra-arena version (the settings class / step signature can differ).

## 5. Swap it into the pipeline
In `src/selfplay/factories.py`, change `make_mock_env` to build `DiambraEnv()`
(and simplify the agents to DIAMBRA's discrete action set). Everything else —
parallel self-play, aggregation, scaling — runs unchanged.

> DIAMBRA instances are heavier than the mock, so the real scaling study comes
> from running MANY instances in parallel (MPI+OpenMP on Discovery), aggregating
> the logs; the per-instance ~164 FPS (sfiii3n) is fine because throughput scales
> with the number of instances.
