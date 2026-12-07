# Faster coverage runs: targeted ATPG and a grader fix (2026-12-06)

## Where the time went

`atpg_grade` is almost all of a run (bp_quad die 1: 2,207 of 2,290 s). Inside one Quaigh group the random
patterns take seconds; the rest is one SAT call per remaining fault, and most of those calls prove a fault
undetectable (group g26 of bp_quad die 1: 5,403 of 13,594 unique faults, 373 s alone). Yet only the 100 k
sampled faults are graded: 678 of them fall in g26. Quaigh was proving faults nobody reads.

The 5x slower obsstr run of bp_quad die 1 (11,136 s against 2,207 s) was contention, not fewer taps: g26 took
8,909 s in that run and 373 s alone. `kept_kind.py` and `cap_chk.py` were running beside the 12 ATPG jobs.

## Targeted ATPG (`scale.py --sample-atpg`)

Quaigh fork, branch `x-support`, commit 87fa5eb: `quaigh atpg --faults-file` targets only listed faults (by
.bench net name). `scale.py --sample-atpg` writes each group's sampled faults and passes them; grading is
unchanged. Groups now run largest first, so no big group starts last.

| Run | Sample | ATPG + grading | Coverage | Missed faults |
|---|---|---|---|---|
| ibex d0, full ATPG | 5,000 | 221 s | 97.2 | 140 |
| ibex d0, targeted | same | 42 s | 97.2 | same 140 |
| bp_quad d1, full ATPG | 100,000 | 2,207 s | 90.70 (regraded) | 9,298 |
| bp_quad d1, targeted | same | 165 s | 90.70 (regraded) | 9,298 |

Whole bp_quad die-1 run: 4 minutes, alone on fs. `patterns_total` in targeted runs no longer counts a complete
test set; use a full run for pattern counts.

Targeting all faults of a small design is slower, not faster: with a 100 k sample on ibex (about every fault),
the targeted run gets every raw fault without Quaigh's fault collapsing (4x more targets). Use it when the
sample is sparse, as on every Open3DBench die.

## Grader bug: branch faults were under-counted

`FaultSim.detects_branch` (`fsim.py`, since 5b7504c) tested activation on the wrong half of the (one, zero)
pair: a pin stuck-at-0 returned "not detected" unless some pattern drove its source to 0. Propagation itself
was right, so the bug could only hide detections. With thousands of patterns per group it rarely mattered;
with one pattern per fault it hid 62 on bp_quad die 1. Fixed; `regrade.py` regrades a finished run from its
saved patterns. bp_quad die 1, full ATPG: 90.56 -> 90.70. All earlier coverages are slightly conservative;
all 91 saved runs regraded in `scale_res/regrade.jsonl` (bp_quad die 1 first in `regrade_bpquad_d1.jsonl`): coverage rises by 0 to 0.63 points (largest: bp_multi die 1, 90.30 -> 90.93). Used-logic coverage against the undivided design rises by at most 0.25 points, and the split still costs at most 3 faults per die (`ceil_res/die_vs_ceiling_regraded.jsonl`).
