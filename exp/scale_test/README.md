# Scale test: bp_quad tiled 4x (2026-12-15)

No public 3D design is near the target (5 M gates, 500 k cross-die signals): Open3DBench's largest is bp_quad
(1.17 M cells, about 52 k cross-die signals); the ICCAD 2022/2023 3D placement contests' largest cases are about
220 k cells; the UCLA 3D-IC suite (arXiv 2608.25155) is chiplet-level, without gate-level netlists.

`tile_design.py` makes K independent copies of a converted design side by side (net names prefixed, placements
offset by a die width, all side files). Checked on ibex x 2: every structural count exactly doubles (the global
budget rounds by one tap). bp_quad x 4 (2 x 2): 14.6 M primitive gates, about 4.7 M cells, 1.46 GB bench. The copies
share nothing, so this tests how the flow scales, not new circuit behaviour.

Stuck-at flow on die 0 (rules 1 + 2, 2 % budget, 100 k sampled faults, targeted ATPG, 10 jobs, wn):
`bpq4_d0.jsonl`, `bpq4_d0.time`.

| Die 0 | bp_quad x 1 | x 4 | Ratio |
|---|---|---|---|
| Die gates | 1,865,507 | 7,462,028 | 4.0 |
| Outbound / inbound | 26,139 / 24,444 | 104,556 / 97,776 | 4.0 |
| Taps / dedicated cells | 7,780 / 700 | 31,118 / 2,791 | 4.0 |
| Coverage (raw) | 87.88 % | 87.86 % | same |
| Peak memory | about 3 GB | 12.35 GB | about 4 |
| Wall time | about 256 s | 1,810 s | 7.1 |

Stage times (s), x 1 -> x 4: parse 15 -> 126 (8.4x), die build 14 -> 301 (22x), sharing 47 -> 318 (6.8x), group split
24 -> 384 (16x), ATPG + grading 157 -> 675 (4.3x). ATPG scales linearly; the die build and the output-group split
scale superlinearly and are what to fix before 5 M-gate dies. Memory is linear (about 1.6 KB per primitive gate).
Not run: a denser split to reach 500 k cross-die signals (step 2), or a genuinely large design.

## Scaling fix (2026-12-16)

Two quadratic steps removed from `scale.py`: the die constructor tested membership in the die-input *list* for every
output (now a set), and the output-group split scanned all die inputs and the whole fault sample for every group (now
an input-position index and a fault-by-site index, keeping the original order). Byte-identical results: ibex die 0
(jsonl, sample, undetected list, all 32 group sub-netlists and fault files) and bp_quad 1x die 0 (382 group files;
`scalefix_bpq_compare.txt`; the only jsonl difference is the new `ctl_own` field).

| bp_quad x 4, die 0 | Before | After |
|---|---|---|
| Die build | 301 s | 140 s (about 5x the 1x time: linear) |
| Group split | 384 s | 363 s (still about 6x for 4x: a superlinear part remains) |
| Total wall time / peak memory | 1,810 s / 12.35 GB | 1,622 s / 11.7 GB |
| Results | cov 87.86 %, 31,118 taps, 2,791 cells | identical |

## Step 2: target density (2026-12-16, wn1, `run_fine4x_wn1.sh`)

bp_quad re-split densely with the placement checkerboard (`resplit.py --target 0.107`, keeps locality): 126,753
cross-die nets per copy, 0.108 per cell; tiled 4x: **about 507 k cross-die signals on 4.7 M cells** (14.6 M primitive
gates, about 13.9 M NAND2 equivalents) - the target's signal count, and its 0.1 signals per cell ratio (per NAND2
equivalent it is 0.036, since a NanGate cell averages about 3 NAND2 equivalents).

Stuck-at flow on die 0 (7.33 M gates, 278,028 outbound / 251,556 inbound nets, rules 1 + 2, 2 % budget, 100 k sampled
faults, 12 jobs): **705 s, 14.4 GB peak**; 82,552 taps (29.7 % of outbound nets), 1,928 dedicated cells, raw coverage
89.26 % (no undivided reference at this size, so no relative coverage). Stage times: parse 74, die build 83, sharing
183, group split 189, ATPG + grading 172 s. Caveat: the copies are independent and the split is a checkerboard, not
a placer's 3D split.
