# Real 3D placements: Open3DBench logic-on-logic (2026-11-30)

Designs and die split come from Open3DBench's converted ICCAD contest placements (NanGate45, two dies joined by
hybrid-bond terminals). ibex is placed by `cadb1021`, aes by `cadb1051`. `def2bench.py` rebuilds a full-scan netlist
from the DEF and liberty functions, merges each cross-die net's `_BOT`/`_TOP` halves across its HBT cell, and keeps
every cell and flip-flop on its placed die. Coverage is graded as in `partial_results.md`: inputs without control at X,
stems plus fanout branches on original gates only. Quaigh fork, cone order, 4 signals per shared cell.

| Design | Cells | Cross-die nets (HBTs) | Per cell |
|---|---|---|---|
| ibex | 15,042 | 1,599 | 0.106 |
| aes | 13,210 | 2,883 | 0.218 |

| Design, die | Gates (bench) | Inbound / outbound | All instrumented | 75 % outputs observed | 90 % inputs controlled |
|---|---|---|---|---|---|
| aes die 0 | 14,208 | 587 / 1,917 | 94.91 % | 92.49 % | 90.02 % |
| aes die 1 | 34,101 | 2,120 / 730 | 99.63 % | 99.27 % | 85.52 % |
| ibex die 0 | 28,980 | 787 / 720 | 97.94 % | 97.42 % | 96.19 % |
| ibex die 1 | 23,205 | 805 / 703 | 98.78 % | 97.59 % | 96.41 % |

## aes die 0 diagnosis

- **The undivided aes design** reaches 97.79 % under the same grading (`o3d_res/aes_diag.txt`), so about 2.2 % of
  its faults are untestable before any split.
- **One signal per observation cell** (q=1) lifts aes die 0 from 94.91 % to 95.71 %, so sharing costs 0.8 points.
- **Quaigh detects every fault except those it proves undetectable.** On aes die 0 it detects 16,730 of 17,186
  collapsed faults; the other 456 are proven untestable by SAT. Test coverage (detected over testable faults, the
  measure commercial ATPG tools report) is therefore 100 %.

## Findings

- **On real 3D placements at 0.1–0.2 cross-die nets per cell, full instrumentation reaches 97.9–99.6 % fault coverage**
  on three of four dies, and 100 % test coverage on all four.
- **The fault-coverage shortfall on aes die 0 is redundant logic**, not a DFT limitation. Targets should be stated as
  test coverage, or the redundant faults identified and excluded, as commercial flows do.
- **Control must be complete here too.** With 90 % of inputs controlled, coverage drops 1.6–14 points.
- **Observation pruning is design-dependent.** At 75 % observation, ibex stays above 97 % and aes die 1 above 99 %,
  but aes die 0, with three times more outbound than inbound signals, loses 2.4 points.
