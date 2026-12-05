# Fewer observation taps: structural selection (2026-12-05)

`scale.py --obs-select structural` drops an outbound tap only if every gate and die input in its fan-in still
reaches another observation point (a scan output or a kept tap). Every fault keeps a path to some observation
point; ATPG decides whether it can use it. Selection takes under a second on ibex and aes, and a few minutes
on the largest dies. Taps with a fan-in over 50,000 nodes are always kept (`--select-cap`).

Each die is graded on the same fault sample as its full-observation run (`fix_*`, or `obsall_*` for ibex and
aes), so the two coverages compare fault for fault. Shared cells, q=16, conflict limit 100,000. Script
`run_obs_fs.sh`, rows `scale_res/obsstr_*.jsonl`, status `scale_res/obs.status`.

| Die | Outbound | Kept | Kept % | Coverage, all taps | Coverage, kept taps | Lost (points) | Observation cells used |
|---|---|---|---|---|---|---|---|
| ibex d0 | 805 | 268 | 33.3 | 96.99 | 96.92 | 0.07 | 586 → 246 |
| ibex d1 | 785 | 320 | 40.8 | 98.11 | 98.11 | 0.00 | 561 → 289 |
| aes d0 | 2,101 | 884 | 42.1 | 93.65 | 93.58 | 0.07 | 858 → 437 |
| aes d1 | 759 | 380 | 50.1 | 99.35 | 99.35 | 0.00 | 113 → 110 |
| jpeg d0 | 6,702 | 5,981 | 89.2 | 76.86 | 76.86 | 0.00 | 419 → 374 |
| jpeg d1 | 6,755 | 6,189 | 91.6 | 99.61 | 99.61 | 0.00 | 423 → 387 |
| bp_fe d0 | 1,445 | 654 | 45.3 | 93.25 | 93.21 | 0.04 | 1,163 → 584 |
| bp_fe d1 | 1,329 | 540 | 40.6 | 93.95 | 93.95 | 0.00 | 1,110 → 493 |
| bp_be d0 | 1,298 | 938 | 72.3 | 89.30 | 89.29 | 0.01 | 1,125 → 837 |
| bp_be d1 | 1,073 | 487 | 45.4 | 94.47 | 94.45 | 0.02 | 1,011 → 476 |
| swerv d0 | 5,327 | 1,576 | 29.6 | 95.61 | 95.58 | 0.03 | 3,603 → 1,405 |
| swerv d1 | 5,217 | 1,870 | 35.8 | 95.66 | 95.64 | 0.02 | 3,449 → 1,624 |
| swerv_wrapper d0 | 2,601 | 1,779 | 68.4 | 94.36 | 94.32 | 0.04 | 2,102 → 1,538 |
| swerv_wrapper d1 | 2,478 | 1,439 | 58.1 | 95.39 | 95.37 | 0.02 | 2,085 → 1,318 |
| bp_multi d0 | 3,643 | 1,878 | 51.6 | 93.22 | 93.20 | 0.02 | 3,222 → 1,753 |
| bp_multi d1 | 3,295 | 2,236 | 67.9 | 90.30 | 90.27 | 0.03 | 2,640 → 1,930 |
| ariane133 d0 | 2,520 | 1,513 | 60.0 | 85.19 | 85.17 | 0.02 | 2,317 → 1,419 |
| ariane133 d1 | 1,851 | 1,335 | 72.1 | 92.20 | 92.06 | 0.14 | 1,681 → 1,247 |
| ariane136 d0 | 2,182 | 1,626 | 74.5 | 93.29 | 93.28 | 0.01 | 1,990 → 1,516 |
| ariane136 d1 | 2,102 | 1,318 | 62.7 | 84.97 | 84.82 | 0.15 | 1,950 → 1,243 |
| bp d0 | 3,936 | 2,624 | 66.7 | 79.18 | 79.15 | 0.03 | 3,547 → 2,466 |
| bp d1 | 3,603 | 2,315 | 64.3 | 81.36 | 81.33 | 0.03 | 3,373 → 2,223 |
| bp_quad cadb0013 d0 | 26,139 | 18,186 | 69.6 | 89.80 | 89.76 | 0.04 | 23,604 → 16,963 |
| bp_quad cadb0013 d1 | 25,558 | 17,616 | 68.9 | 90.56 | 90.55 | 0.01 | 23,112 → 16,413 |

Coverage here is over all sampled faults, unused logic included, as in the `fix_*` rows; only the difference matters.

## Findings

- **Dropping taps this way costs at most 0.15 points on any die**, and usually under 0.05.
- **How many taps go depends on the design:** 30–50 % kept on swerv, ibex, aes, bp_fe; 60–75 % on ariane, bp,
  bp_quad; about 90 % on jpeg. About 65 % are kept over all dies.
- **Many kept taps are flip-flop outputs that only go to the other die** (`kept_kind.py`,
  `ceil_res/kept_kind_partial.txt`): 3,903 of 5,981 on jpeg d0, and about 360 of 1,300–1,500 on ariane133. Such a
  net has no other path to observation on its die, so the structural rule keeps it. If the scan chain shifts out
  from that Q pin, as in a mux-D scan cell, a stuck-at fault on the net is already caught by the chain test, and
  the tap could go too: jpeg d0 would keep 2,078 taps (31 %), ariane133 d0 about 1,150 (46 %). This depends on
  how the scan cell is built and is not counted in the table.
- **The 50,000-node cap keeps no extra taps.** Rerunning the selection with a cap of 10,000,000 on ariane133,
  ariane136, jpeg, bp, bp_multi and swerv (12 dies) gives the same kept count on every die (`cap_chk.py`,
  `ceil_res/cap_all.txt`). Every kept tap is needed by some node's last path to observation.

## Cost

Per cross-die signal, from `timing/area_study.md` (sky130 GE): the injector is 1.3 GE (einvn_0) or about 0.6 GE
(custom transmission gate in a 4-bit cell), and each observed signal adds an XOR leaf of 2.3 GE.

| Injector | All taps | 65 % of taps kept | 40 % of taps kept |
|---|---|---|---|
| einvn_0 | 3.6 GE | 2.8 GE | 2.2 GE |
| Transmission gate, 4-bit cell | 2.9 GE | 2.1 GE | 1.5 GE |

At 500 k cross-die signals against 5 M GE of logic, 2.8 GE is about 28 % and 2.1 GE about 21 % of the logic,
down from 36 % and 29 %.

## Related methods

- Choosing where to observe is observation-point selection, as in test point insertion (Touba and McCluskey,
  VTS 1996); here the candidates are limited to the outbound bond nets. Wrapper-cell reduction for pre-bond test
  (Agrawal and Chakrabarty, ITC 2013; Ho et al., SOCC 2019) shares cells but taps every outbound net.
- That a stuck net on a scan flip-flop's output is caught by the scan chain (flush) test is standard
  (Bushnell and Agrawal, *Essentials of Electronic Testing*, 2000); whether it applies depends on the scan cell.
