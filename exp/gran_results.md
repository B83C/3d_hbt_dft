# Cut granularity: from module-like splits to gate level (2026-12-15)

Same designs, two-die splits of increasing density: cell-level KaHyPar min-cut with k = 2, 16, 128, 1024 blocks
assigned to two dies by size, the placer's own Open3DBench split (the realistic gate-level point), and a random
cell-level split (labelled upper bound, no locality). Structural part: `part_gran.py`, `run_gran_fs.sh`,
`part_res/gran.jsonl`. ATPG part (coverage per point) to follow on wn1.

**Tap budget.** "1 % budget" is the same `--tap-budget F` as everywhere else (`scale.py`, `SparseDie.budget_drop`):
after rules 1 + 2, drop the kept taps that protect the fewest private nodes until the private nodes given up reach
F = 1 % of the observed nodes. The 24-die headline uses the same definition but picks F per die from {0, 0.5, 1,
2} % to keep test coverage >= 97.5 % (28.4 % of outbound nets tapped; most dies at 1-2 %). Here F is fixed at 1 %
for every split so the splits compare with each other; the ATPG part reports each point's coverage, which shows
whether it clears 97.5 %. Rule 2 (no tap on flip-flop outputs crossing the die) is applied to the stuck-at points
only; the at-speed points (`run_gtf.sh`) run with rule 2 off (`--no-ff-chain`), as the at-speed recipe requires.

## Cost model, per cross-die signal (sky130 GE)

| Scheme | Components | Typical GE per signal |
|---|---|---|
| Ours | TG injector 0.75 per inbound net + XOR leaf 2.3 per rule 1 + 2 tap (1 % budget) + scan cell 7 per dedicated cell after disjoint-cone sharing | 1.1-2.2 |
| Series-MUX reuse (the DFT of Agrawal ITC13, Ho 2019, Kumar 2011) | 2:1 MUX 3 per inbound net (in series) + XOR leaf 2.3 per outbound net not driven by a flip-flop + scan cell 7 per dedicated cell after sharing | 4.1-8.5 |
| Full wrapper, no sharing | scan cell + MUX (7 + 3) per inbound net + scan cell 7 per outbound net | about 17 |

Reconciling with `obs_results.md` (Baselines, 4845ac6): there "full wrapper" was 5.3 GE (MUX + XOR) or 3.05 GE (TG +
XOR) per signal, counting the per-signal gates but not scan cells (implicitly shared). That is close to the
series-MUX reuse row here. So: **ours is about 1/3 of the papers' series-MUX scheme and about 1/2 of a TG + XOR
wrapper; the 1/10 ratio holds only against a literal wrapper with a scan cell per signal.**

"% logic" below = DFT GE / number of library cells x 100. A NanGate cell averages more than 1 GE, so true
percentages of logic area are lower by that factor and are not directly comparable to the 15.9 % headline (which
divides by GE at 5 M gates).

## Results (one KaHyPar seed per point)

| Design, split | Cross-die signals | per cell | per mm2 | Ours GE/sig | MUX reuse GE/sig | Ours % | MUX reuse % | Crossings per path, mean / max |
|---|---|---|---|---|---|---|---|---|
| ibex k = 2 | 336 | 0.021 | 14,933 | 3.74 | 8.51 | 8.0 | 18.2 | 4.0 / 6 |
| ibex k = 16 | 848 | 0.054 | 37,689 | 1.82 | 6.13 | 9.8 | 33.0 | 8.8 / 14 |
| ibex k = 128 | 1,672 | 0.106 | 74,311 | 1.59 | 5.58 | 16.9 | 59.3 | 11.5 / 16 |
| ibex k = 1024 | 3,061 | 0.195 | 136,044 | 1.57 | 5.34 | 30.7 | 104.0 | 14.0 / 19 |
| ibex placer | 1,590 | 0.101 | 70,667 | 1.69 | 5.71 | 17.1 | 57.7 | 10.2 / 15 |
| aes k = 2 | 164 | 0.012 | 10,496 | 1.82 | 4.22 | 2.2 | 5.1 | 0.7 / 3 |
| aes k = 1024 | 3,719 | 0.276 | 238,016 | 1.51 | 6.06 | 41.7 | 167.2 | 2.3 / 11 |
| aes placer | 2,860 | 0.212 | 183,040 | 1.66 | 6.13 | 35.1 | 130.0 | 1.9 / 8 |
| jpeg k = 2 | 345 | 0.005 | 3,833 | 1.13 | 5.99 | 0.6 | 3.1 | 1.0 / 4 |
| jpeg k = 1024 | 6,235 | 0.094 | 69,278 | 1.77 | 5.07 | 16.6 | 47.7 | 5.2 / 15 |
| jpeg placer | 13,457 | 0.203 | 149,522 | 2.20 | 4.10 | 44.8 | 83.3 | 2.6 / 16 |
| bp_be k = 2 | 219 | 0.004 | 730 | 0.98 | 4.93 | 0.5 | 2.2 | 0.6 / 5 |
| bp_be k = 1024 | 5,567 | 0.116 | 18,557 | 1.32 | 5.31 | 15.3 | 61.4 | 3.7 / 16 |
| bp_be placer | 2,371 | 0.049 | 7,903 | 1.83 | 5.50 | 9.0 | 27.1 | 3.3 / 13 |
| ariane133 k = 2 | 1,088 | 0.007 | 1,088 | 2.76 | 6.41 | 1.9 | 4.3 | 1.6 / 7 |
| ariane133 k = 1024 | 14,361 | 0.089 | 14,361 | 1.41 | 5.30 | 12.5 | 47.2 | 12.1 / 33 |
| ariane133 placer | 4,371 | 0.027 | 4,371 | 1.76 | 5.77 | 4.8 | 15.6 | 6.1 / 20 |

All points, including k = 16 and 128 and the random upper bound: `part_res/gran.jsonl`.

## Coverage per split (ATPG part, 2026-12-15)

Same splits (saved by `part_gran.py`, identical cut sizes), each die graded against its design's undivided reference
on one whole-design sample: stuck-at 100 k faults (`gran_prep_fs.sh` / `gran_fs2.sh` on fs; cmp_ceiling, rules 1 + 2,
1 % budget) and at-speed 2,000 sites (`run_gtf.sh` on wn; full recipe: rule 2 off, flip-flop D injectors,
flip-flop-only sharing, launch-capable cells, 1 % budget; reference at conflict limit 100 k). Each die uses its share
of the sample (`gran_filter.py`, `tf_loc.py --sites-file`). Table: `gran_res/coverage_table.txt` (`gran_ana.py`).

| Design | Splits (signals per cell) | Stuck-at relative, both dies | At-speed relative, both dies |
|---|---|---|---|
| ibex | 0.021-0.195 | 98.59-98.94 % | 97.5-99.4 % |
| aes | 0.012-0.276 | 98.67-99.16 % | 98.5-99.3 % |
| jpeg | 0.005-0.203 | 98.21-99.66 % | 97.9-99.2 % |
| bp_be | 0.004-0.116 | 97.83-99.02 % | 97.8-99.2 % |
| ariane133 | 0.007-0.089 | 98.15-98.85 % | 96.7-99.2 % |

- **Coverage does not depend on cut density.** All 50 stuck-at die points are >= 97.83 % (fixed 1 % budget, no
  per-die tuning); at-speed 96.7-99.4 %, one point below 97.5 % (ariane133 placer split d1, 96.7 %).
- So across the range, the schemes differ in cost and timing, not coverage: ours 1.1-2.2 GE per signal and 2-4 ps
  per crossing; series-MUX reuse 4.1-8.5 GE and one MUX delay per crossing, with crossings per path growing to
  12-14 at gate-level density.
- Not run: the random split (no locality; structural upper bound only).

**Prior schemes' coverage on the same splits (2026-12-16, `gran_prior_fs.sh`, `gran_res/prior_vs_ours.txt`).**
Stuck-at, same whole-design samples and references, all 5 designs x 5 splits x 2 dies (100 runs, none failed):
series-MUX reuse (rule 2 + sharing, every outbound net not driven by a flip-flop observed) median 100.00 % (min
99.99 %); full wrapper median 100.00 % (min 98.95 %, one point; the known wrapper-run grading artefact). Ours at the
1 % budget: median 98.78 % (97.83-99.66 %), i.e. 1.2 points lower (range 0.3-2.2): the budget's trade. Observing
every rule 1 + 2 tap instead (matrix readout at the same area, `matrix_results.md`) closes it to 99.9-100 %. So the
prior schemes buy about 1 point of coverage at 3-15x the area per signal and one series MUX per crossing.

- **Coarse cuts (<= 0.04 signals per cell): everything is cheap in absolute terms** (ours 0.5-10 %, MUX reuse
  2-33 %), but the schemes do not converge per signal: ours stays 2-5x cheaper.
- **At about 0.1 signals per cell (the target's 500 k / 5 M), MUX reuse needs 47-104 % against ours 12.5-17 %.**
  Ours is also above 10-15 % on ibex and jpeg at that density.
- **Timing is where series MUXes break**: die crossings per combinational path grow with density (ariane133 mean
  1.6 -> 12.1, ibex 4.0 -> 14.0); every crossing of a series-MUX scheme pays a MUX delay. On real placements this
  measured 38-54 % of the clock period (`timing/README.md`). Ours adds 2-4 ps per crossing (SPICE).
- The placer's splits are not uniformly the densest: on ariane133 and bp_be they are coarser than k = 1024.
