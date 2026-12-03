# bp_quad, 1.17 M logic cells (preliminary, 2026-12-01; wrapper comparison rerun 2026-12-02)

> **Correction, 2026-12-03: outbound nets driven by die inputs were not counted.** A net driven on a die by a
> flip-flop Q or a chip input and used on the other die crosses the bond, but `scale.py` and `reuse_exp.py` only
> counted nets driven by gates. Those nets got no observation, so coverage here is too low and the cross-die signal and
> cell counts too small (4–36 % more outbound nets on most dies; jpeg die 0 almost three times as many). On jpeg die 0
> the fix raises used-logic coverage from 91.32 % to 100 %. Reruns are in progress; timing and the area model do not use
> this code and are unaffected.

> ATPG completeness: the tables before the wrapper comparison used a Quaigh that skipped some testable faults
> (`xor_results.md`). The rerun moved whole-die coverage by at most 0.06 points. A fault missed here is still not shown to
> be untestable.

Open3DBench's bp_quad (tcad25 placement): 932 k combinational and 238 k sequential cells, plus 220 SRAM macros. This is
not the 5 M-gate, 500 k-signal target. Corrected converter (QN = NOT(Q)), fixed Quaigh fork, `scale.py`, every inbound
signal controlled and every outbound signal observed, up to 16 signals per cell. Stuck-at faults; 100,000 sampled
faults per die, 95 % intervals. All four dies are done. The full-wrapper
baseline is done for all four dies.

| Run | Inbound / outbound on the die | Fault coverage | Used logic only | Used logic, cell-pin faults only |
|---|---|---|---|---|
| Real placement, die 0 | 17,740 / 17,954 | 89.53 ± 0.19 % | 96.90 ± 0.11 % | 96.10 % |
| Real placement, die 1 | 19,330 / 16,582 | 90.87 ± 0.18 % | 97.67 ± 0.10 % | 96.96 % |
| Re-split, die 0 | 69,250 / 66,180 | 91.02 ± 0.18 % | 98.11 ± 0.09 % | 97.55 % |
| Re-split, die 1 | 70,990 / 65,425 | 91.27 ± 0.17 % | 98.30 ± 0.08 % | 97.74 % |

The real placement has 39,814 cross-die nets (0.034 per logic cell). The re-split has 140,239 (0.120 per cell). Its log
says 0.0992 because `resplit.py` counted the converter's QN inverters as cells; that is now fixed.

- **Plain fault coverage is below 97 % on all four dies.** Real die 0 is below 97 % by every measure in the table.
  Real die 1 is 96.96 % on cell-pin faults, a point estimate whose sampling error straddles 97 %.
- **"Used logic"** leaves out faults with no path to any output in the undivided full-scan netlist. This comes from
  connectivity, not from ATPG. Most are on flip-flop QN pins that drive nothing.
- **"Cell-pin faults only"** also leaves out faults on nets the converter creates inside cells, and on QN-inverter
  inputs. This is an approximation: input pins on single-fanout nets are not listed separately. Counting this way
  barely changes plain coverage and lowers used-logic coverage, so internal faults do not explain the shortfall.
- **Split check:** 33 (real die 0), 21 (real die 1), 87 and 100 (re-split) sampled faults have an output path in the full design but not on their own die. All
  are on flip-flop or macro outputs, with no combinational gates involved. They count as missed.
- **Open assumption:** SRAM read data and chip inputs are assumed controllable, and SRAM outputs can be chosen as
  control sources. That needs justification.

## Shared cells against a full wrapper, fault by fault (rerun 2026-12-02)

Rerun on fs with Quaigh `9d3a7bb` (fault-skipping fixes). Each die's shared-cell run and full-wrapper run use the same
100,000 sampled faults; this section counts used logic only. The wrapper has a dedicated cell on every cross-die signal
(`cmp_wrapper.py`). Rows: `scale_res/v9d_*.jsonl`, comparison `scale_res/v9d_cmp.jsonl`.

| Die | Used faults sampled | Missed by both | Missed only with sharing | Missed only with the wrapper | Used-logic coverage, shared / wrapper |
|---|---|---|---|---|---|
| Real placement, die 0 | 92,389 | 2,854 | 0 | 3 | 96.91 % / 96.91 % |
| Real placement, die 1 | 93,031 | 2,159 | 0 | 9 | 97.68 % / 97.67 % |
| Re-split, die 0 | 92,735 | 1,740 | 0 | 67 | 98.12 % / 98.05 % |
| Re-split, die 1 | 92,824 | 1,561 | 0 | 53 | 98.32 % / 98.26 % |

- **Sharing misses no fault that the full wrapper detects, on any of the four dies**, at up to 16 signals per cell and up
  to 0.12 cross-die nets per cell. The 7 to 17 faults that only sharing missed in the first run disappeared with the
  Quaigh fault-skipping fixes.
- **A full wrapper does not close the gap.** Every fault missed with sharing is also missed with the wrapper.
- **Every fault missed only with the wrapper is on a flip-flop output, macro output or chip input** (3, 9, 67 and 53).
  The likely cause is that sharing reuses such outputs as control sources, which makes them testable; not checked one
  by one.
- Whole-die fault coverage, all faults, shared / wrapper: real die 0 89.54 / 89.54 %, real die 1 90.88 / 90.87 %,
  re-split die 0 91.03 / 90.96 %, re-split die 1 91.29 / 91.23 %. These are within 0.06 points of the first run, so the
  tables above this section still hold.

## Missed faults explained by constants in the design

`diag_const.py` propagates the design's 20,758 tie cells through the undivided netlist, giving 88,231 constant nets.
A missed fault is explained if it sets a constant net to its own value ("tied"), or if constant inputs block every
path from it ("blocked"). A constant that crosses the bond becomes controllable on the receiving die, so a fault that
is untestable in the full design can be testable pre-bond. The check is therefore repeated on the die netlist with its
DFT, and a fault counts only if both agree. None of those faults was ever detected, on any die. The first version used
only the full netlist, and 40 to 125 of its faults per die were detected; it was rejected.

| Die | Missed, used logic | Tied | Blocked | Unexplained | Used-logic coverage | Also without constant-explained faults |
|---|---|---|---|---|---|---|
| Real placement, die 0 | 2,862 | 918 | 346 | 1,598 | 96.90 % | 98.25 % |
| Real placement, die 1 | 2,164 | 529 | 230 | 1,405 | 97.67 % | 98.48 % |
| Re-split, die 0 | 1,757 | 708 | 260 | 789 | 98.11 % | 99.14 % |
| Re-split, die 1 | 1,574 | 635 | 269 | 670 | 98.30 % | 99.27 % |

Without both groups of untestable faults, unused logic and constants, coverage is 98.25 to 99.27 %. Both groups are
found from structure, not from ATPG results. **This is not plain fault coverage, which stays at 89.5 to 91.3 %.**
Whether the 97 % target excludes these faults must be confirmed with the problem owner. The unexplained faults have
not been traced.

An earlier real die 0 figure (92.87 %) came from the invalid Q/QN model. Do not use it.
Raw rows: `scale_res/bpq_*.jsonl`, `unused_res/bp_quad_*.jsonl`, `unused_res/breakdown_*.jsonl`, `unused_res/wrapper_cmp_*.jsonl`, `unused_res/constants_bpquad.jsonl`, `scale_res/fw_*.jsonl`.
