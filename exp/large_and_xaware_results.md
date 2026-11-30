# Large designs and X-aware ATPG (2026-11-30)

Grading as in `partial_results.md`: `fsim.py`, uncontrolled cross-die inputs at X, original faults only
(stems plus fanout branches). Patterns from the Quaigh fork in `tools/quaigh` (not in this repo): sparse
detection storage cut peak memory on the b18 die from 13 GB to 0.48 GB, with identical patterns, and lets
b19 run in one piece.

## 1. Large designs at hybrid-bond density (KaHyPar k=4096, cone order, 4 signals per shared cell)

| Design | Cross-die nets per gate | Die-0 gates | Cross-die in / out | Outputs observed | Coverage | Patterns |
|---|---|---|---|---|---|---|
| b18 | 0.110 | 55,621 | 5,950 / 5,357 | 100% | 99.75 % | 5,047 |
| b18 | 0.110 | 55,621 | 5,950 / 5,357 | 75% | 98.36 % | 5,588 |
| b19 | 0.082 | 112,312 | 9,281 / 7,751 | 100% | 99.74 % | 8,945 |
| b19 | 0.082 | 112,312 | 9,281 / 7,751 | 75% | 98.54 % | 9,796 |

The 97 % target holds from b17 (30 k gates) to b19 (225 k gates) with every input controlled, including when
only the 75 % largest-cone outputs are observed.

## 2. X-aware against plain pattern generation (k=1024, all outputs observed)

"Plain" gives Quaigh the uncontrolled inputs as free inputs. "X-aware" passes them with the fork's new
`--x-inputs` option: three-valued simulation and a dual-rail SAT miter. Both are graded with the inputs at X.

| Design | Inputs controlled | Plain | X-aware | Plain time | X-aware time |
|---|---|---|---|---|---|
| b20 | 50% | 58.92 % | 59.62 % | 0.6 min | 54 min |
| b20 | 75% | 80.99 % | 81.72 % | 0.6 min | 22 min |
| b20 | 90% | 89.62 % | 90.47 % | 0.6 min | 12 min |
| b22 | 50% | 62.88 % | 63.83 % | 1.1 min | 120 min |
| b22 | 75% | 80.86 % | 81.70 % | 1.1 min | 50 min |
| b22 | 90% | 90.68 % | 91.16 % | 0.9 min | 26 min |

## Findings

1. **X-aware generation adds only 0.5–1 point.** Patterns generated without knowledge of X were already close to
   the best achievable, so the earlier partial-instrumentation numbers stand.
2. **The limit is structural.** An uncontrolled input puts X on its whole fan-out cone; no pattern recovers that.
   This confirms that every inbound cross-die signal needs an injector.
3. **X-aware generation costs 10–100 times more run time**, spent in the dual-rail SAT search. Use it for final
   numbers, not for sweeps.
