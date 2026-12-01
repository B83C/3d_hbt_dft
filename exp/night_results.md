# Overnight improvement experiments (2026-12-01)

> **Superseded, 2026-12-01: converter error.** `def2bench.py` modelled a flip-flop's Q and QN as two independent
> inputs. ATPG could set them freely, and sharing could use one flip-flop as two control sources. Every coverage,
> sharing and cell-count result below for **ibex, aes or bp_quad** is invalid. QN is now NOT(Q). ITC99 results and
> the OpenROAD timing results do not use this converter's netlists and are unaffected.
> The guided-observation runs below also predate the Quaigh lost-pattern fix.

## Guided observation, rerun with the corrected converter and fixed Quaigh (2026-12-01)

This replaces section 1 below. Every inbound signal is controlled. Outbound signals are added in 5 % steps until coverage
is within 0.2 points of observing all of them. Stuck-at faults, all faults counted, including logic that is unused in the
full design. Rows: `night_res_fixed/`.

| Die | Outbound signals | All observed | Guided | Outbound observed | First round at or above 97 % |
|---|---|---|---|---|---|
| aes_d0 | 1,946 | 93.61 % | 93.53 % | 46 % | never |
| aes_d1 | 730 | 99.36 % | 99.21 % | 49 % | 35 % |
| b17 | 1,489 | 99.81 % | 99.76 % | 45 % | 30 % |
| b20 | 969 | 99.87 % | 99.87 % | 52 % | 40 % |
| b21 | 1,009 | 99.95 % | 99.80 % | 50 % | 35 % |
| b22 | 1,201 | 99.97 % | 99.97 % | 53 % | 35 % |
| ibex_d0 | 741 | 96.98 % | 96.81 % | 60 % | never |
| ibex_d1 | 716 | 98.03 % | 97.87 % | 45 % | 35 % |

- **Observing 45-60 % of outbound signals is enough to get within 0.2 points** on all eight dies.
- **aes die 0 and ibex die 0 never reach 97 %**, because they are below it even with every output observed.
- This uses a greedy selection with one seed, so it is not a proven minimum. Quaigh's XOR fault skipping
  (`xor_results.md`) is still present. It cost at most 0.08 points on ibex and aes and is not measured on ITC99, so small
  differences are provisional.
- The area and timing savings from observing fewer signals have not been measured.

Section 2, sharing, is being rerun. Its ibex and aes rows are invalid.

---


Eight dies: ITC99 b17, b20, b21, b22 (KaHyPar k=1024, about 0.1 cross-die nets per gate, die 0) and both dies of
the real Open3DBench placements of ibex and aes. Honest grading: uncontrolled inputs at X, original faults only
(stems plus fanout branches), Quaigh fork. Script: `improve_exp.py`; batch: `overnight.sh`; raw rows: `night_res/`.

## 1. ATPG-guided observation

All inbound signals are controlled. Observation starts empty; each round runs ATPG and fault simulation, scores
each unobserved outbound signal by the undetected faults in its pre-bond fan-in cone, and observes the best 5 %.
It stops within 0.2 points of full observation.

| Die | Outbound signals | Full observation | Guided result | Outbound observed | First round at or above 97 % |
|---|---|---|---|---|---|
| aes_d0 | 1,917 | 94.91 % | 94.84 % | 45 % | never (design ceiling 94.9 %) |
| aes_d1 | 730 | 99.63 % | 99.49 % | 49 % | 35 % |
| b17 | 1,489 | 99.81 % | 99.76 % | 45 % | 30 % |
| b20 | 969 | 99.87 % | 99.87 % | 52 % | 40 % |
| b21 | 1,009 | 99.95 % | 99.80 % | 50 % | 35 % |
| b22 | 1,201 | 99.97 % | 99.97 % | 53 % | 35 % |
| ibex_d0 | 720 | 97.94 % | 97.89 % | 60 % | 50 % |
| ibex_d1 | 703 | 98.82 % | 98.82 % | 50 % | 35 % |

For comparison, observing outputs in largest-cone order needed 90 % or more to come within 0.5 points of full
(`partial_results.md`). Guided selection needs 45–60 %.

## 2. Sharing: disjoint-cone rule (wcm) against overlap allowed (ovl)

Every signal instrumented. q is the most signals one shared scan cell may serve. "Cells used" counts existing scan
cells plus new wrapper cells that serve at least one cross-die signal.

| Die | Rule | q | Control cells used | Observation cells used | New wrapper cells | Coverage |
|---|---|---|---|---|---|---|
| aes_d0 | wcm | 4 | 152 | 859 | 462 | 94.91 % |
| aes_d0 | wcm | 8 | 80 | 859 | 462 | 94.91 % |
| aes_d0 | wcm | 16 | 47 | 859 | 462 | 94.91 % |
| aes_d0 | wcm | 32 | 36 | 859 | 462 | 94.91 % |
| aes_d0 | ovl | 4 | 147 | 480 | 83 | 81.65 % |
| aes_d0 | ovl | 8 | 74 | 240 | 0 | 75.87 % |
| aes_d0 | ovl | 16 | 37 | 120 | 0 | 71.35 % |
| aes_d0 | ovl | 32 | 19 | 60 | 0 | 68.66 % |
| aes_d1 | wcm | 4 | 548 | 183 | 307 | 99.63 % |
| aes_d1 | wcm | 8 | 290 | 92 | 0 | 99.60 % |
| aes_d1 | wcm | 16 | 166 | 47 | 0 | 99.49 % |
| aes_d1 | wcm | 32 | 96 | 41 | 0 | 99.49 % |
| aes_d1 | ovl | 4 | 530 | 183 | 289 | 91.32 % |
| aes_d1 | ovl | 8 | 265 | 92 | 0 | 81.76 % |
| aes_d1 | ovl | 16 | 133 | 46 | 0 | 70.98 % |
| aes_d1 | ovl | 32 | 67 | 23 | 0 | 56.34 % |
| b17 | wcm | 4 | 478 | 373 | 0 | 99.81 % |
| b17 | wcm | 8 | 240 | 281 | 0 | 99.81 % |
| b17 | wcm | 16 | 224 | 281 | 0 | 99.81 % |
| b17 | wcm | 32 | 224 | 281 | 0 | 99.81 % |
| b17 | ovl | 4 | 478 | 373 | 0 | 90.18 % |
| b17 | ovl | 8 | 239 | 187 | 0 | 88.57 % |
| b17 | ovl | 16 | 120 | 94 | 0 | 85.37 % |
| b17 | ovl | 32 | 60 | 47 | 0 | 81.86 % |
| b20 | wcm | 4 | 286 | 340 | 227 | 99.87 % |
| b20 | wcm | 8 | 145 | 340 | 182 | 99.87 % |
| b20 | wcm | 16 | 117 | 340 | 182 | 99.87 % |
| b20 | wcm | 32 | 117 | 340 | 182 | 99.87 % |
| b20 | ovl | 4 | 286 | 243 | 45 | 93.14 % |
| b20 | ovl | 8 | 143 | 122 | 0 | 89.37 % |
| b20 | ovl | 16 | 72 | 61 | 0 | 82.98 % |
| b20 | ovl | 32 | 36 | 31 | 0 | 78.10 % |
| b21 | wcm | 4 | 278 | 390 | 234 | 99.95 % |
| b21 | wcm | 8 | 141 | 390 | 223 | 99.95 % |
| b21 | wcm | 16 | 127 | 390 | 223 | 99.95 % |
| b21 | wcm | 32 | 127 | 390 | 223 | 99.94 % |
| b21 | ovl | 4 | 277 | 253 | 10 | 94.50 % |
| b21 | ovl | 8 | 139 | 127 | 0 | 89.53 % |
| b21 | ovl | 16 | 70 | 64 | 0 | 84.99 % |
| b21 | ovl | 32 | 35 | 32 | 0 | 77.83 % |
| b22 | wcm | 4 | 342 | 486 | 231 | 99.97 % |
| b22 | wcm | 8 | 173 | 486 | 231 | 99.97 % |
| b22 | wcm | 16 | 96 | 486 | 231 | 99.94 % |
| b22 | wcm | 32 | 96 | 486 | 231 | 99.97 % |
| b22 | ovl | 4 | 340 | 301 | 0 | 88.66 % |
| b22 | ovl | 8 | 170 | 151 | 0 | 84.43 % |
| b22 | ovl | 16 | 85 | 76 | 0 | 81.85 % |
| b22 | ovl | 32 | 43 | 38 | 0 | 75.99 % |
| ibex_d0 | wcm | 4 | 283 | 381 | 12 | 97.94 % |
| ibex_d0 | wcm | 8 | 279 | 381 | 12 | 97.92 % |
| ibex_d0 | wcm | 16 | 277 | 381 | 12 | 97.93 % |
| ibex_d0 | wcm | 32 | 275 | 381 | 12 | 97.93 % |
| ibex_d0 | ovl | 4 | 197 | 180 | 0 | 80.75 % |
| ibex_d0 | ovl | 8 | 99 | 90 | 0 | 77.82 % |
| ibex_d0 | ovl | 16 | 50 | 45 | 0 | 73.14 % |
| ibex_d1 | wcm | 4 | 315 | 273 | 0 | 98.82 % |
| ibex_d1 | wcm | 8 | 315 | 273 | 0 | 98.80 % |
| ibex_d1 | wcm | 16 | 315 | 273 | 0 | 98.79 % |
| ibex_d1 | wcm | 32 | 315 | 273 | 0 | 98.88 % |
| ibex_d1 | ovl | 4 | 202 | 176 | 0 | 89.82 % |
| ibex_d1 | ovl | 8 | 101 | 88 | 0 | 85.69 % |
| ibex_d1 | ovl | 16 | 51 | 44 | 0 | 79.69 % |
| ibex_d1 | ovl | 32 | 26 | 22 | 0 | 71.63 % |

## Findings

1. **Guided observation halves the observation cost.** Within 0.2 points of full coverage with 45–60 % of outbound
   signals observed, and at or above 97 % with 30–50 % on every die except aes die 0, whose ceiling is redundant
   logic. Each unobserved signal saves one XOR leaf (about 2.3 GE in sky130) and its timing load.
2. **Overlap sharing is not viable.** Allowing overlapping cones to share a cell loses 5–43 points of coverage,
   worse as q grows. Shared observation XORs cancel each other and shared control values correlate. The
   disjoint-cone rule of papers 11 and 13 is essential, contrary to the small relaxation gains reported by Ho et al.
3. **Disjoint-cone sharing is free up to q=32.** Coverage stays within 0.15 points while control cells drop 2–6 times
   (b17 478 to 224, aes die 1 548 to 96) and new wrapper flip-flops mostly disappear. Observation cells stop
   shrinking early, because compatible partners run out.
4. **Combined recipe:** inject on every inbound signal, share control sources at large q under the disjoint-cone rule,
   and observe only the ATPG-selected half of outbound signals.
