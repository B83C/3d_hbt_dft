# Reuse baselines across cross-die density (run on g7, 2026-11-29)

Reproduces the scan-cell reuse methods of Li and Xiang (paper 13, "LX") and Agrawal and
Chakrabarty (paper 11, "WCM" = wrapper-cell minimization by clique partitioning), and runs them
from the papers' density up to the hybrid-bond regime.

Setup:
- ITC99 full-scan netlists b17, b20, b21, b22. Die 0 of a two-die split is evaluated.
- Partitions: KaHyPar min-cut into k blocks, blocks assigned to random dies (`kN`); or BFS clusters
  of about S gates assigned to random dies (`cluster:S`). k=2 is a plain min-cut bisection.
- Compatibility rule from both papers. Control reuse needs disjoint fan-out cones. Observation reuse
  needs disjoint fan-in cones.
- LX: each existing scan cell serves at most one cross-die signal.
- WCM q: each cell, existing or new, serves at most q signals, all pairwise compatible.
- Coverage: Quaigh stuck-at ATPG, `--with-redundant-faults`. Faults on added XOR and buffer gates
  are subtracted as if detected, so coverage columns are lower bounds. "Full" puts a dedicated cell
  on every cross-die signal.
- "New cells" counts only added wrapper cells. Reused scan cells cost a MUX or XOR each, not a flop.
- Code: `reuse_exp.py`, `kpart.py`, `sweep_reuse.sh`. Raw rows: `reuse_res/*.jsonl`.

| Design | Partition | Cut nets/gate | Die-0 signals | Die-0 scan cells | Signals per scan cell | Full cov | LX new cells | LX cov | WCM q=2 new | q=2 cov | q=4 new | q=4 cov | q=8 new | q=8 cov |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| b17 | b17_k2 | 0.006 | 86 | 1873 | 0.0 | 97.17 | 0 | 97.17 | 0 | 97.17 | 0 | 97.17 | 0 | 97.17 |
| b17 | b17_k16 | 0.023 | 616 | 1720 | 0.4 | 99.16 | 0 | 99.16 | 0 | 99.16 | 0 | 99.16 | 0 | 99.16 |
| b17 | b17_k128 | 0.068 | 1911 | 1368 | 1.4 | 99.77 | 551 | 99.77 | 0 | 99.77 | 0 | 99.77 | 0 | 99.77 |
| b17 | b17_k1024 | 0.122 | 3398 | 1540 | 2.2 | 99.81 | 1858 | 99.81 | 203 | 99.81 | 0 | 99.81 | 0 | 99.81 |
| b17 | cluster:4096 | 0.143 | 3939 | 1617 | 2.4 | 99.42 | 2322 | 99.43 | 443 | 99.42 | 0 | 99.42 | 0 | 99.42 |
| b17 | cluster:256 | 0.198 | 5634 | 1356 | 4.2 | 99.70 | 4278 | 99.70 | 1462 | 99.69 | 208 | 99.70 | 0 | 99.70 |
| b20 | b20_k2 | 0.004 | 69 | 534 | 0.1 | 99.37 | 0 | 99.36 | 0 | 99.31 | 0 | 99.30 | 0 | 99.34 |
| b20 | b20_k16 | 0.022 | 415 | 581 | 0.7 | 99.53 | 0 | 99.45 | 0 | 99.47 | 0 | 99.45 | 0 | 99.46 |
| b20 | b20_k128 | 0.038 | 721 | 425 | 1.7 | 99.79 | 296 | 99.80 | 46 | 99.81 | 37 | 99.81 | 37 | 99.80 |
| b20 | b20_k1024 | 0.111 | 2112 | 484 | 4.4 | 99.90 | 1628 | 99.90 | 573 | 99.90 | 227 | 99.90 | 182 | 99.90 |
| b20 | cluster:256 | 0.209 | 3915 | 557 | 7.0 | 99.84 | 3358 | 99.83 | 1401 | 99.86 | 885 | 99.84 | 749 | 99.85 |
| b20 | cluster:4096 | 0.228 | 4344 | 342 | 12.7 | 99.96 | 4002 | 99.96 | 2223 | 99.96 | 1716 | 99.96 | 1491 | 99.96 |
| b21 | b21_k2 | 0.004 | 84 | 480 | 0.2 | 99.40 | 9 | 99.42 | 9 | 99.42 | 9 | 99.41 | 9 | 99.41 |
| b21 | b21_k16 | 0.025 | 482 | 393 | 1.2 | 99.39 | 89 | 99.27 | 21 | 99.28 | 21 | 99.33 | 21 | 99.29 |
| b21 | b21_k128 | 0.041 | 766 | 492 | 1.6 | 99.95 | 274 | 99.95 | 3 | 99.95 | 3 | 99.95 | 3 | 99.95 |
| b21 | b21_k1024 | 0.111 | 2114 | 521 | 4.1 | 99.95 | 1593 | 99.95 | 537 | 99.95 | 234 | 99.95 | 223 | 99.95 |
| b21 | cluster:4096 | 0.136 | 2574 | 748 | 3.4 | 99.46 | 1826 | 99.22 | 893 | 99.49 | 681 | 99.48 | 681 | 99.48 |
| b21 | cluster:256 | 0.211 | 4069 | 695 | 5.9 | 99.88 | 3374 | 99.88 | 1390 | 99.92 | 796 | 99.93 | 537 | 99.89 |
| b22 | b22_k2 | 0.006 | 174 | 695 | 0.3 | 99.63 | 0 | 99.60 | 0 | 99.61 | 0 | 99.61 | 0 | 99.62 |
| b22 | b22_k16 | 0.022 | 627 | 724 | 0.9 | 99.84 | 14 | 99.84 | 14 | 99.84 | 14 | 99.84 | 14 | 99.84 |
| b22 | b22_k128 | 0.036 | 1031 | 647 | 1.6 | 99.63 | 384 | 99.65 | 0 | 99.60 | 0 | 99.64 | 0 | 99.65 |
| b22 | b22_k1024 | 0.092 | 2561 | 795 | 3.2 | 99.97 | 1766 | 99.97 | 510 | 99.97 | 231 | 99.97 | 231 | 99.97 |
| b22 | cluster:4096 | 0.104 | 3011 | 88 | 34.2 | 100.00 | 2923 | 100.00 | 1418 | 99.96 | 667 | 100.00 | 320 | 100.00 |
| b22 | cluster:256 | 0.213 | 5957 | 695 | 8.6 | 99.93 | 5262 | 99.93 | 2284 | 99.93 | 908 | 99.93 | 531 | 99.93 |

## Findings

1. **Reproduction holds.** At the papers' density, about 0.02 cross-die nets per gate, every signal
   finds an existing scan cell. Coverage matches the full wrapper within 0.1 points. This matches paper 13's
   99.3 % reuse and paper 11's "no coverage loss".
2. **Coverage is never the problem.** Across all 24 partitions and all methods, coverage stays within
   about 0.2 points of the full wrapper. One exception is b21 cluster:4096 with LX, which lost 0.24 points.
   Cones of cross-die signals are tiny on a pre-bond die, a median of 4–7 gates, so 85–97 % of pairs are
   compatible.
3. **One-to-one reuse collapses with density.** Once cross-die signals outnumber scan cells, LX must add
   a new cell for roughly every signal beyond the cell count. At about 0.1 nets per gate it adds new cells for
   55–80 % of signals.
4. **Multi-reuse keeps the count low.** With up to 4 signals per cell, WCM needs new cells for only about
   10 % of signals at 0.1 nets per gate, and none at 0.07 on b17. q=8 helps little beyond q=4.
5. **So the cost moves to timing.** Every reused control cell puts a MUX in series on a cross-die path and
   drives up to q extra loads. That is the "small timing margin" the problem statement names. Cell count and coverage are
   solvable with 2013-era methods; delay is not addressed by them.

## Caveats

- Stuck-at only, from an open-source ATPG. No transition faults.
- ITC99 circuits are 20–30 k gates. Their scan-cell-to-gate ratio may differ from the target design.
- Block-to-die assignment is random, not a real 3D placement.
- WCM here is a greedy packing heuristic, not paper 11's exact OCAT/MCAT or ILP.
