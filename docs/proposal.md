# Project Proposal

**Title:** Parallel Self-Play & Scaling for Fighting-Game AI
**Course:** CSCI 596 · Option I (Programming) · Individual

## 1. Goal / Motivation
Self-play training (the AlphaZero lineage) is fundamentally a parallel-computing problem: an agent must
play enormous numbers of matches, and the resulting trajectories must be aggregated and analyzed. A
fighting game is an imperfect-information game with mixed-strategy ("yomi") dynamics — there is no single
dominant action, so self-play must discover strategic, randomized play rather than a deterministic
solution. **Goal:** quantify how parallel self-play scales on a real commercial fighting game, and
identify the bottlenecks (startup, load imbalance, hardware heterogeneity) that cap that scaling.

## 2. Specific Objectives
1. Run parallel self-play on a real fighting game — **Street Fighter II: Special Champion Edition** via stable-retro — with many concurrent emulator instances (one per process), behind a small env interface that also admits a mock engine and a DIAMBRA backend.
2. Reduce the match logs to statistics, win rates, and an opening book with local pandas aggregation.
3. Conduct **strong- and weak-scaling studies** of parallel match generation; analyze load imbalance and heterogeneous-core effects.
4. Scale out to **MPI + OpenMP across nodes** on the USC CARC Discovery cluster.

## 3. Previous Work
Self-play training (AlphaZero and successors) and parallel Monte Carlo Tree Search are well established;
the engineering challenge is throughput. Open fighting-game environments (stable-retro, DIAMBRA Arena,
FightingICE) provide programmatic, headless game simulation; *FightLadder* (arXiv:2406.02081) benchmarks
competitive self-play on stable-retro fighting games.

## 4. Techniques
- stable-retro (Gymnasium) driving Street Fighter II; one emulator per process for data-parallel self-play.
- `multiprocessing` now → **MPI + OpenMP** orchestration on Discovery (Slurm).
- Local pandas aggregation of logs into match statistics and an opening book.
- Strong/weak scaling methodology (as in Assignments 4–6).

## 5. Expected Results
- Strong/weak scaling curves for parallel self-play, with the point where speedup leaves the ideal line.
- Quantified load-imbalance / heterogeneous-core effect (e.g. performance vs efficiency cores), and how it changes on homogeneous cluster nodes.
- A working opening-book retrieval demo over the learned statistics, and a visualization of agent decisions.
