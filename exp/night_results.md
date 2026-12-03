# Guided observation and sharing (rerun 2026-12-02)

> **Correction, 2026-12-03: outbound nets driven by die inputs were not counted.** A net driven on a die by a
> flip-flop Q or a chip input and used on the other die crosses the bond, but `scale.py` and `reuse_exp.py` only
> counted nets driven by gates. Those nets got no observation, so coverage here is too low and the cross-die signal and
> cell counts too small (4–36 % more outbound nets on most dies; jpeg die 0 almost three times as many). On jpeg die 0
> the fix raises used-logic coverage from 91.32 % to 100 %. Reruns are in progress; timing and the area model do not use
> this code and are unaffected.

> This replaces the original version, whose ibex and aes results were invalid (Q and QN as independent inputs). All runs
> here use the corrected converter and Quaigh `9d3a7bb`, with the lost-pattern and fault-skipping fixes. The old text is
> in git history. Rows: `night_res_9d3a7bb/`. `night_res_fixed/` is the same batch before the fault-skipping fixes, with
> identical cell assignments for sharing: ibex die 1 rises by about 0.1 points; every other die changes by at most 0.03.
> `night_res/` holds the original rows: do not use its ibex and aes rows.

Eight dies: ITC99 b17, b20, b21, b22 (KaHyPar k=1024, about 0.1 cross-die nets per gate, die 0) and both dies of the
Open3DBench placements of ibex and aes. Stuck-at faults, uncontrolled inputs at X, original faults only (stems plus
fanout branches). **All faults count, including logic that is unused in the full design.** One random seed. Script:
`improve_exp.py`; batch: `overnight.sh`.

## 1. ATPG-guided observation

All inbound signals are controlled. Observation starts empty. Each round runs ATPG and fault simulation, scores every
unobserved outbound signal by the undetected faults in its pre-bond fan-in cone, and observes the best 5 %. It stops
within 0.2 points of observing everything.

| Die | Outbound signals | All observed | Guided | Outbound observed | First round at or above 97 % |
|---|---|---|---|---|---|
| aes_d0 | 1,946 | 93.62 % | 93.53 % | 46 % | never |
| aes_d1 | 730 | 99.36 % | 99.22 % | 49 % | 35 % |
| b17 | 1,489 | 99.81 % | 99.76 % | 45 % | 30 % |
| b20 | 969 | 99.87 % | 99.87 % | 52 % | 40 % |
| b21 | 1,009 | 99.95 % | 99.80 % | 50 % | 35 % |
| b22 | 1,201 | 99.97 % | 99.97 % | 53 % | 35 % |
| ibex_d0 | 741 | 96.98 % | 96.82 % | 60 % | never |
| ibex_d1 | 716 | 98.11 % | 97.99 % | 45 % | 35 % |

- **Observing 45-60 % of outbound signals is enough to get within 0.2 points** on all eight dies.
- **aes die 0 and ibex die 0 never reach 97 %**: they are below it even with every output observed.
- The selection is greedy, so this is not a proven minimum. Area and timing savings have not been measured.

## 2. Sharing

Every signal has a test cell. q is the most signals one cell may serve. wcm shares only when the logic cones do not
overlap; ovl allows overlap. "Used" counts existing scan cells plus new cells; "new" counts only the added ones.

- **Disjoint-cone sharing costs almost no coverage:** on each die, q=4 to q=32 differ by at most 0.01 points.
- **Allowing overlap loses 5.3 to 43.3 points** against disjoint-cone sharing at the same q.
- **How much a larger q reduces control cells depends on the design.** An earlier version said 2-6 times everywhere.
  That is wrong for ibex:

| Die | Inbound signals | Control cells, q=4 | q=8 | q=16 | q=32 | Reduction, q=4 to q=32 |
|---|---|---|---|---|---|---|
| aes_d0 | 587 | 152 | 80 | 47 | 36 | 4.2x |
| aes_d1 | 2,120 | 548 | 290 | 167 | 99 | 5.5x |
| b17 | 1,909 | 478 | 240 | 224 | 224 | 2.1x |
| b20 | 1,143 | 286 | 145 | 117 | 117 | 2.4x |
| b21 | 1,105 | 278 | 141 | 127 | 127 | 2.2x |
| b22 | 1,360 | 342 | 173 | 96 | 96 | 3.6x |
| ibex_d0 | 787 | 277 | 269 | 266 | 266 | 1.0x |
| ibex_d1 | 805 | 302 | 302 | 302 | 302 | 1.0x |

- **q=16 already gets most of the reduction, and q=8 most of it on b17, b20 and b21.** q=32 only helps further on the
  two aes dies. Why ibex gains so little has not been checked; more overlap between its cones is a possible cause.
- **New control cells reach zero by q=16 on every die. New observation cells mostly do not shrink:** aes die 0, b20,
  b21, b22 and ibex die 0 need the same number at every q. Only aes die 1 drops, from 70 to 0. An earlier version said
  new cells mostly disappear, which is only true for control.
- Cells used is not area: reused scan cells are counted too, and injector, observation and wiring costs are separate.
- A cell serving more signals drives a longer net. Wirelength and routing at high q have not been measured.

| Die | Rule | q | Control cells used | of which new | Observation cells used | of which new | Coverage |
|---|---|---|---|---|---|---|---|
| aes_d0 | wcm | 4 | 152 | 0 | 859 | 462 | 93.62 % |
| aes_d0 | wcm | 8 | 80 | 0 | 859 | 462 | 93.62 % |
| aes_d0 | wcm | 16 | 47 | 0 | 859 | 462 | 93.62 % |
| aes_d0 | wcm | 32 | 36 | 0 | 859 | 462 | 93.61 % |
| aes_d0 | ovl | 4 | 147 | 0 | 487 | 90 | 80.44 % |
| aes_d0 | ovl | 8 | 74 | 0 | 244 | 0 | 74.68 % |
| aes_d0 | ovl | 16 | 37 | 0 | 122 | 0 | 70.49 % |
| aes_d0 | ovl | 32 | 19 | 0 | 61 | 0 | 68.01 % |
| aes_d1 | wcm | 4 | 548 | 339 | 183 | 70 | 99.36 % |
| aes_d1 | wcm | 8 | 290 | 81 | 92 | 0 | 99.36 % |
| aes_d1 | wcm | 16 | 167 | 0 | 47 | 0 | 99.36 % |
| aes_d1 | wcm | 32 | 99 | 0 | 41 | 0 | 99.35 % |
| aes_d1 | ovl | 4 | 530 | 321 | 183 | 70 | 89.78 % |
| aes_d1 | ovl | 8 | 265 | 56 | 92 | 0 | 81.33 % |
| aes_d1 | ovl | 16 | 133 | 0 | 46 | 0 | 70.55 % |
| aes_d1 | ovl | 32 | 67 | 0 | 23 | 0 | 56.09 % |
| b17 | wcm | 4 | 478 | 0 | 373 | 0 | 99.81 % |
| b17 | wcm | 8 | 240 | 0 | 281 | 0 | 99.81 % |
| b17 | wcm | 16 | 224 | 0 | 281 | 0 | 99.81 % |
| b17 | wcm | 32 | 224 | 0 | 281 | 0 | 99.81 % |
| b17 | ovl | 4 | 478 | 0 | 373 | 0 | 90.18 % |
| b17 | ovl | 8 | 239 | 0 | 187 | 0 | 88.57 % |
| b17 | ovl | 16 | 120 | 0 | 94 | 0 | 85.37 % |
| b17 | ovl | 32 | 60 | 0 | 47 | 0 | 81.86 % |
| b20 | wcm | 4 | 286 | 45 | 340 | 182 | 99.87 % |
| b20 | wcm | 8 | 145 | 0 | 340 | 182 | 99.87 % |
| b20 | wcm | 16 | 117 | 0 | 340 | 182 | 99.87 % |
| b20 | wcm | 32 | 117 | 0 | 340 | 182 | 99.87 % |
| b20 | ovl | 4 | 286 | 45 | 243 | 0 | 93.14 % |
| b20 | ovl | 8 | 143 | 0 | 122 | 0 | 89.37 % |
| b20 | ovl | 16 | 72 | 0 | 61 | 0 | 82.98 % |
| b20 | ovl | 32 | 36 | 0 | 31 | 0 | 78.10 % |
| b21 | wcm | 4 | 278 | 11 | 390 | 223 | 99.95 % |
| b21 | wcm | 8 | 141 | 0 | 390 | 223 | 99.95 % |
| b21 | wcm | 16 | 127 | 0 | 390 | 223 | 99.95 % |
| b21 | wcm | 32 | 127 | 0 | 390 | 223 | 99.95 % |
| b21 | ovl | 4 | 277 | 10 | 253 | 0 | 94.50 % |
| b21 | ovl | 8 | 139 | 0 | 127 | 0 | 89.53 % |
| b21 | ovl | 16 | 70 | 0 | 64 | 0 | 84.99 % |
| b21 | ovl | 32 | 35 | 0 | 32 | 0 | 77.83 % |
| b22 | wcm | 4 | 342 | 0 | 486 | 231 | 99.97 % |
| b22 | wcm | 8 | 173 | 0 | 486 | 231 | 99.97 % |
| b22 | wcm | 16 | 96 | 0 | 486 | 231 | 99.97 % |
| b22 | wcm | 32 | 96 | 0 | 486 | 231 | 99.97 % |
| b22 | ovl | 4 | 340 | 0 | 301 | 0 | 88.66 % |
| b22 | ovl | 8 | 170 | 0 | 151 | 0 | 84.43 % |
| b22 | ovl | 16 | 85 | 0 | 76 | 0 | 81.85 % |
| b22 | ovl | 32 | 43 | 0 | 38 | 0 | 75.99 % |
| ibex_d0 | wcm | 4 | 277 | 0 | 381 | 12 | 96.98 % |
| ibex_d0 | wcm | 8 | 269 | 0 | 381 | 12 | 96.98 % |
| ibex_d0 | wcm | 16 | 266 | 0 | 381 | 12 | 96.98 % |
| ibex_d0 | wcm | 32 | 266 | 0 | 381 | 12 | 96.98 % |
| ibex_d0 | ovl | 4 | 197 | 0 | 186 | 0 | 78.38 % |
| ibex_d0 | ovl | 8 | 99 | 0 | 93 | 0 | 75.28 % |
| ibex_d0 | ovl | 16 | 50 | 0 | 47 | 0 | 71.01 % |
| ibex_d0 | ovl | 32 | 25 | 0 | 24 | 0 | 67.98 % |
| ibex_d1 | wcm | 4 | 302 | 0 | 277 | 0 | 98.11 % |
| ibex_d1 | wcm | 8 | 302 | 0 | 277 | 0 | 98.11 % |
| ibex_d1 | wcm | 16 | 302 | 0 | 277 | 0 | 98.11 % |
| ibex_d1 | wcm | 32 | 302 | 0 | 277 | 0 | 98.11 % |
| ibex_d1 | ovl | 4 | 202 | 0 | 179 | 0 | 92.77 % |
| ibex_d1 | ovl | 8 | 101 | 0 | 90 | 0 | 84.44 % |
| ibex_d1 | ovl | 16 | 51 | 0 | 45 | 0 | 79.15 % |
| ibex_d1 | ovl | 32 | 26 | 0 | 23 | 0 | 69.93 % |
