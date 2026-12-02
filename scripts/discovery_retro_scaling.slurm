#!/bin/bash
# Strong + weak scaling of Street Fighter II self-play under MPI on Discovery.
# Prereq (once): pip install stable-retro in ~/fightscale-venv and
#                python -m retro.import <your SF II ROM folder>
# Submit from the repo root:   sbatch scripts/discovery_retro_scaling.slurm
#SBATCH --job-name=fightscale-sf2
#SBATCH --partition=main
#SBATCH --nodes=2
#SBATCH --ntasks=32
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu=2G
#SBATCH --time=01:00:00
#SBATCH --output=fightscale_sf2_%j.out

module purge
module load gcc/13.3.0 openmpi/5.0.5 python/3.11.9
source ~/fightscale-venv/bin/activate
cd ~/fightscale
export PYGLET_HEADLESS=true

OUT=results/mpi_retro_scaling.jsonl
: > "$OUT"

STRONG_TOTAL=128   # fixed total SF II matches, split across ranks
WEAK_PER=4         # SF II matches per rank, held constant
RANKS="1 2 4 8 16 32"

echo "=== SF II strong scaling (total=$STRONG_TOTAL) ==="
for n in $RANKS; do
  srun --ntasks=$n --cpus-per-task=1 python scripts/mpi_retro_scaling.py \
       --total $STRONG_TOTAL --mode strong --out "$OUT"
done

echo "=== SF II weak scaling (per-rank=$WEAK_PER) ==="
for n in $RANKS; do
  srun --ntasks=$n --cpus-per-task=1 python scripts/mpi_retro_scaling.py \
       --per-rank $WEAK_PER --mode weak --out "$OUT"
done

echo "DONE -> $OUT"
