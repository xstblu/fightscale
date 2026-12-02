#!/bin/bash
# Strong + weak scaling of MPI self-play on Discovery.
# Submit from the repo root:   sbatch scripts/discovery_scaling.slurm
#
# Adjust --partition / --account to your allocation if needed.
#SBATCH --job-name=fightscale-mpi
#SBATCH --partition=main
#SBATCH --nodes=2
#SBATCH --ntasks=32
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu=1G
#SBATCH --time=00:30:00
#SBATCH --output=fightscale_%j.out
##SBATCH --account=<your_project_account>   # uncomment + set if sbatch asks for one

module purge
module load gcc/13.3.0 openmpi/5.0.5 python/3.11.9
source ~/fightscale-venv/bin/activate
cd ~/fightscale

OUT=results/mpi_scaling.jsonl
: > "$OUT"   # start clean

STRONG_TOTAL=1000000     # fixed total matches, split across ranks
WEAK_PER=100000          # matches per rank, held constant
RANKS="1 2 4 8 16 32"

echo "=== strong scaling (total=$STRONG_TOTAL) ==="
for n in $RANKS; do
  srun --ntasks=$n --cpus-per-task=1 python scripts/mpi_scaling.py \
       --total $STRONG_TOTAL --mode strong --out "$OUT"
done

echo "=== weak scaling (per-rank=$WEAK_PER) ==="
for n in $RANKS; do
  srun --ntasks=$n --cpus-per-task=1 python scripts/mpi_scaling.py \
       --per-rank $WEAK_PER --mode weak --out "$OUT"
done

echo "DONE -> $OUT"
