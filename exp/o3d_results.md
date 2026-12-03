# Real 3D placements: Open3DBench logic-on-logic (2026-11-30)

> **Correction, 2026-12-03: outbound nets driven by die inputs were not counted.** A net driven on a die by a
> flip-flop Q or a chip input and used on the other die crosses the bond, but `scale.py` and `reuse_exp.py` only
> counted nets driven by gates. Those nets got no observation, so coverage here is too low and the cross-die signal and
> cell counts too small (4–36 % more outbound nets on most dies; jpeg die 0 almost three times as many). On jpeg die 0
> the fix raises used-logic coverage from 91.32 % to 100 %. Reruns are in progress; timing and the area model do not use
> this code and are unaffected.

> ATPG completeness: Quaigh skips some XOR faults, so faults missed here are not all proven untestable. See `xor_results.md`.

> **Superseded, 2026-12-01: converter error.** `def2bench.py` modelled a flip-flop's Q and QN as two independent
> inputs. ATPG could set them freely, and sharing could use one flip-flop as two control sources. Every coverage,
> sharing and cell-count result below for **ibex, aes or bp_quad** is invalid. QN is now NOT(Q). ITC99 results and
> the OpenROAD timing results do not use this converter's netlists and are unaffected.

Corrected results (every inbound signal controlled, every outbound signal observed, up to 4 signals per cell,
stuck-at faults, fixed Quaigh fork; script `unused.py`, rows `unused_res/small_fixed.jsonl`):

| Die | Published fault coverage (invalid) | Corrected fault coverage | Unused faults | Coverage of used logic |
|---|---|---|---|---|
| aes die 0 | 94.91 % | 93.61 % | 3,090 of 50,584 | 99.71 % |
| aes die 1 | 99.63 % | 99.36 % | 684 of 109,308 | 99.98 % |
| ibex die 0 | 97.94 % | 96.98 % | 2,088 of 101,518 | 99.01 % |
| ibex die 1 | 98.79 % | 98.03 % | 1,476 of 82,382 | 99.81 % |

"Unused" faults have no path to any output in the full, undivided netlist, such as a flip-flop output connected to
nothing. This is decided from connectivity alone, so faults lost to the split, X, sharing or ATPG still count as
missed. Plain fault coverage is below 97 % on aes die 0 and ibex die 0. SRAM read-data pins and chip inputs are
still treated as controllable.

---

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
  collapsed faults; the other 456 are proven untestable by SAT. This alone does not justify a coverage claim; see
  the correction below.

## Correction (2026-12-01): adjusted coverage

An earlier version claimed 100 % test coverage on all four dies. Only aes die 0 had been checked, and excluding every
fault ATPG proves untestable gives 100 % by construction, even with no DFT. `testcov.py` excludes a fault only if it
stays undetected with a dedicated control and observation point on every cross-die signal. Faults lost to the split,
to X or to sharing count against the scheme. The no-DFT rows show that the measure can fail.

| Die | Scheme | Fault coverage | Testable faults lost | Adjusted coverage |
|---|---|---|---|---|
| aes_d0 | full wrapper | 94.84 % | 0 | 100.00 % |
| aes_d0 | shared q=4 | 94.91 % | 3 | 99.99 % |
| aes_d0 | shared q=32 | 94.91 % | 2 | 100.00 % |
| aes_d0 | no DFT | 10.42 % | 40,333 | 12.46 % |
| aes_d1 | full wrapper | 99.48 % | 0 | 100.00 % |
| aes_d1 | shared q=4 | 99.63 % | 0 | 100.00 % |
| aes_d1 | shared q=32 | 99.49 % | 0 | 100.00 % |
| aes_d1 | no DFT | 0.21 % | 106,502 | 0.35 % |
| ibex_d0 | full wrapper | 97.93 % | 0 | 100.00 % |
| ibex_d0 | shared q=4 | 97.94 % | 0 | 100.00 % |
| ibex_d0 | shared q=32 | 97.93 % | 9 | 99.99 % |
| ibex_d0 | no DFT | 3.14 % | 92,870 | 3.34 % |
| ibex_d1 | full wrapper | 98.88 % | 0 | 100.00 % |
| ibex_d1 | shared q=4 | 98.79 % | 84 | 99.89 % |
| ibex_d1 | shared q=32 | 98.82 % | 58 | 99.93 % |
| ibex_d1 | no DFT | 13.13 % | 67,319 | 13.45 % |

Caveats: the full-wrapper row is 100 % by definition. Excluded faults are undetected there, not each proven redundant
by SAT, and Quaigh does not target stem faults on inputs with fanout, so the excluded set may be slightly too large.
Branch faults follow each netlist's fanout, so the fault sets differ slightly between schemes; that is why a shared
scheme can show higher fault coverage than the full wrapper. Adjusted coverage is approximate. It is not
commercial-tool test coverage. Stuck-at faults only.

## Findings

- **On real 3D placements at 0.1–0.2 cross-die nets per cell, full instrumentation reaches 97.9–99.6 % fault coverage**
  on three of four dies. aes die 0 reaches 94.9 %, below 97 %. Adjusted coverage is at least 99.89 % on all four dies.
- **The shortfall on aes die 0 is not caused by sharing.** A full wrapper does no better (94.84 %). Whether 97 % is met
  there depends on whether the target counts such faults, which needs confirming with the problem owner.
- **Control must be complete here too.** With 90 % of inputs controlled, coverage drops 1.6–14 points.
- **Observation pruning is design-dependent.** At 75 % observation, ibex stays above 97 % and aes die 1 above 99 %,
  but aes die 0, with three times more outbound than inbound signals, loses 2.4 points.
