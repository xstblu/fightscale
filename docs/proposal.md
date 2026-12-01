# Project Proposal

**Title:** Parallel Self-Play and a Distributed Data Pipeline for Fighting-Game AI: A Scaling Study
**Course:** CSCI 596 · Option I (Programming) · Individual

## 1. Goal / Motivation
Self-play training (the AlphaZero lineage) is fundamentally a parallel-computing and distributed-data problem: an agent must play enormous numbers of matches, and the resulting trajectories must be aggregated and analyzed at scale. A fighting game is an imperfect-information game with mixed-strategy ("yomi") dynamics — there is no single dominant action, so self-play must discover strategic, randomized play rather than a deterministic solution. **Goal:** quantify how parallel self-play and the downstream data pipeline scale, and identify the bottlenecks (load imbalance, communication/shuffle) that cap that scaling.

## 2. Specific Objectives
1. Run parallel self-play on an open fighting-game environment (DIAMBRA Arena, Street Fighter III: 3rd Strike): many concurrent instances driven by a search/policy agent, orchestrated with MPI + OpenMP across cores and nodes.
2. Build a distributed data pipeline on Apache Spark, storing self-play logs in Delta Lake and computing match statistics, state-value estimates, and an opening book.
3. Conduct strong- and weak-scaling studies of both stages; analyze load imbalance and communication/shuffle.
4. Visualize agent decisions and aggregate match statistics.

## 3. Previous Work
Self-play training (AlphaZero and successors) and parallel Monte Carlo Tree Search are well established; the engineering challenge is throughput and the data engineering around massive self-play logs. Open fighting-game AI environments (DIAMBRA Arena, FightingICE) provide programmatic, headless game simulation. Distributed data processing on Spark is the standard tool for aggregating large event logs.

## 4. Techniques
- DIAMBRA Arena (Python / Gym); many concurrent instances for data-parallel self-play.
- MPI + OpenMP orchestration on the USC CARC Discovery cluster (Slurm).
- Apache Spark + Delta Lake for the data pipeline; partition/shuffle tuning.
- Strong/weak scaling methodology (as in Assignments 4–6).

## 5. Expected Results
- Strong/weak scaling curves for both stages, with a head-to-head view of where each hits its ceiling.
- Quantified effect of partitioning/load-balancing on power-law / skewed work.
- A working opening-book + recommendation-style retrieval demo over the learned statistics, and a visualization of agent decisions.
