# Fewer observation taps: structural selection (2026-12-05)

`scale.py --obs-select structural` drops an outbound tap only if every gate and die input in its fan-in still
reaches another observation point (a scan output or a kept tap). Every fault keeps a path to some observation
point; ATPG decides whether it can use it. Selection took under a second on ibex and aes, and a few minutes
on the largest dies. Taps with a fan-in over 50,000 nodes were always kept (`--select-cap`, removed 2026-12-11).

**Update 2026-12-11: one pass, same taps.** The kept set is exactly the sink-most outbound nets, those with no
observation point (scan output or other outbound net) downstream on the die. Every node upstream of a dropped
tap still reaches a kept tap or scan output by following outbound nets down; a sink-most tap is the only
observation point its own net reaches, so the set is minimal and unique. `select_observed` now computes it in
one reverse-topological pass. On all 24 dies, with and without `--ff-chain`, it returns the same list as the
greedy (48 of 48 identical, `ceil_res/select_onepass.txt`), 1.5 s instead of 29 s on bp_quad. No fan-in cones, so
no cap.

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
- **The 50,000-node cap keeps no extra taps** (cap since removed, see the update above). Rerunning the selection with a cap of 10,000,000 on ariane133,
  ariane136, jpeg, bp, bp_multi and swerv (12 dies) gives the same kept count on every die (`cap_chk.py`,
  `ceil_res/cap_all.txt`). Every kept tap is needed by some node's last path to observation.

## Flip-flop rule: no tap where the scan chain already observes the net (2026-12-07)

`scale.py --ff-chain` drops the tap on every outbound net driven directly by a scan flip-flop Q, and credits its
stem faults to the chain (flush) test. Assumption: a mux-D scan cell whose scan path leaves from the functional Q
pin. SRAM read data (`<design>.macroin`, written by `def2bench.py`) and chip inputs do not count. Prior work reuses
scan flip-flops as wrapper cells the same way (Agrawal, Chakrabarty and Widialaksono, TCAD 2015; Ho et al., SoCC
2019). Targeted ATPG, same samples as the structural runs; structural coverage is regraded. Script `run_ffc_fs.sh`,
rows `scale_res/ffc_*.jsonl`, table `ffc_table.py`.

| Die | Outbound | Driven by scan FF Q | Kept, structural | Kept, + FF rule | Kept % | Coverage, structural | Coverage, + FF rule | Change | Observation cells |
|---|---|---|---|---|---|---|---|---|---|
| aes d0 | 2,101 | 155 | 884 | 868 | 41.3 | 93.58 | 93.58 | +0.00 | 437 → 436 |
| aes d1 | 759 | 29 | 380 | 379 | 49.9 | 99.35 | 99.35 | +0.00 | 110 → 110 |
| ariane133_tcad25 d0 | 2,520 | 180 | 1,513 | 1,507 | 59.8 | 85.54 | 85.54 | +0.00 | 1,419 → 1,414 |
| ariane133_tcad25 d1 | 1,851 | 149 | 1,335 | 1,254 | 67.7 | 92.12 | 92.11 | -0.01 | 1,247 → 1,174 |
| ariane136_tcad25 d0 | 2,182 | 176 | 1,626 | 1,599 | 73.3 | 93.32 | 93.32 | +0.00 | 1,516 → 1,492 |
| ariane136_tcad25 d1 | 2,102 | 260 | 1,318 | 1,174 | 55.9 | 84.95 | 84.95 | +0.00 | 1,243 → 1,118 |
| bp_be_tcad25 d0 | 1,298 | 84 | 938 | 925 | 71.3 | 89.29 | 89.29 | +0.00 | 837 → 828 |
| bp_be_tcad25 d1 | 1,073 | 35 | 487 | 485 | 45.2 | 94.45 | 94.45 | +0.00 | 476 → 474 |
| bp_fe_tcad25 d0 | 1,445 | 62 | 654 | 645 | 44.6 | 93.21 | 93.21 | +0.00 | 584 → 577 |
| bp_fe_tcad25 d1 | 1,329 | 74 | 540 | 536 | 40.3 | 93.95 | 93.95 | +0.00 | 493 → 489 |
| bp_multi_tcad25 d0 | 3,643 | 222 | 1,878 | 1,854 | 50.9 | 93.23 | 93.23 | +0.00 | 1,753 → 1,731 |
| bp_multi_tcad25 d1 | 3,295 | 443 | 2,236 | 2,068 | 62.8 | 90.90 | 90.90 | +0.00 | 1,930 → 1,803 |
| bp_quad_cadb0013 d0 | 26,139 | 1,972 | 18,186 | 17,899 | 68.5 | 89.95 | 89.95 | +0.00 | 16,963 → 16,716 |
| bp_quad_cadb0013 d1 | 25,558 | 1,998 | 17,616 | 17,285 | 67.6 | 90.70 | 90.70 | +0.00 | 16,413 → 16,137 |
| bp_tcad25 d0 | 3,936 | 405 | 2,624 | 2,579 | 65.5 | 79.30 | 79.30 | +0.00 | 2,466 → 2,430 |
| bp_tcad25 d1 | 3,603 | 109 | 2,315 | 2,308 | 64.1 | 81.44 | 81.44 | +0.00 | 2,223 → 2,216 |
| ibex d0 | 805 | 64 | 268 | 268 | 33.3 | 96.94 | 96.94 | +0.00 | 246 → 246 |
| ibex d1 | 785 | 69 | 320 | 320 | 40.8 | 98.11 | 98.11 | +0.00 | 289 → 289 |
| jpeg_cadb1021 d0 | 6,702 | 4,369 | 5,981 | 2,078 | 31.0 | 76.86 | 76.86 | +0.00 | 374 → 130 |
| jpeg_cadb1021 d1 | 6,755 | 0 | 6,189 | 6,189 | 91.6 | 99.62 | 99.62 | +0.00 | 387 → 387 |
| swerv_cadb1021 d0 | 5,327 | 1,124 | 1,576 | 1,509 | 28.3 | 95.58 | 95.58 | +0.00 | 1,405 → 1,350 |
| swerv_cadb1021 d1 | 5,217 | 951 | 1,870 | 1,831 | 35.1 | 95.64 | 95.64 | +0.00 | 1,624 → 1,593 |
| swerv_wrapper_tcad25 d0 | 2,601 | 503 | 1,779 | 1,524 | 58.6 | 94.33 | 94.33 | +0.00 | 1,538 → 1,344 |
| swerv_wrapper_tcad25 d1 | 2,478 | 309 | 1,439 | 1,292 | 52.1 | 95.39 | 95.39 | +0.00 | 1,318 → 1,209 |

All dies: 113,504 outbound; kept 73,952 (65.2 %) -> 68,376 (60.2 %)
Mean of per-die kept fractions with the FF rule: 54.1 %
einvn_0: 2.80 GE -> 2.69 GE per signal (26.9 % of 5 M GE at 500 k signals)
4-bit TG cell: 2.10 GE -> 1.99 GE per signal (19.9 % of 5 M GE at 500 k signals)

- **No coverage lost** (at most 0.01 points), as expected: only faults the chain test catches lose their tap.
- **The gain is small except on jpeg die 0** (89 % -> 31 % of taps kept). Over all dies the kept share falls from
  65 % to 60 %: most flip-flop outputs that cross the bond also feed logic on their own die, and the structural
  rule had already dropped them.
- **What the remaining taps carry** (`kept_kind2.py`, `ceil_res/kept_kind2.txt`): about 8 % are SRAM read data
  (droppable only if memory BIST compares the read outputs), about 90 % are gate outputs whose fan-in has logic
  with no other path to observation.
- **Most of those taps protect very little** (`private_dist.py`, `ceil_res/private_dist.txt`): on ariane, bp,
  bp_multi and bp_quad, dropping the half of kept taps that protect the fewest private nodes gives up 0.3-1.9 % of
  the observed nodes. Small designs (jpeg, aes) are 3-15 %. That is the next lever: spend the coverage slack
  (test coverage is 99.7-100 % against a 97 % target), see the tap-budget sweep.

## Tap budget: spend the coverage slack (2026-12-08)

`scale.py --tap-budget F` drops, after the flip-flop rule, the kept taps that protect the fewest private nodes
(nodes with no other path to observation) until the dropped private nodes reach F of the observed nodes.
Sweep on all 24 dies at F = 0.5, 1, 2 % (`tb_table.py`, `scale_res/tb005_* tb01_* tb02_*`); test coverage
against the undivided design on all 24 dies (`ceil_res/tb_vs_ceiling.jsonl`; the last 12 ceiling runs on
2026-12-14, `run_ceil2_fs.sh`, `scale_res/ceil2.status`).

| Budget | Taps kept, pooled | Lowest test coverage, 24 dies | GE per signal, TG / einvn_0 |
|---|---|---|---|
| none | 60.2 % | 99.88 % | 1.99 / 2.69 |
| 0.5 % | 43.0 % | 99.32 % (aes d0) | 1.59 / 2.29 |
| 1 % | 36.2 % | 97.45 % (ariane136 d0) | 1.43 / 2.13 |
| 2 % | 26.9 % | 95.50 % (ibex d1) | 1.22 / 1.92 |

- Coverage lost is about equal to F (0.4-0.6 points at 0.5 %), but varies more at 2 % (1.8-4.4 points):
  a few dies (ariane136, ibex, swerv) have more private nodes per tap at the low end.
- **Per-die budget** (`adaptive_budget.py`): the largest swept budget with test coverage >= 97.5 %
  (0.5 point margin for sampling). All 24 dies measured against a ceiling run. Result: 28.4 % of outbound
  nets tapped, **1.25 GE per signal with the TG injector at the estimated 0.6 GE (12.5 % of logic; 1.40 GE, 14.0 %, with the
  drawn 0.75 GE cell), 1.95 GE with einvn_0 (19.5 %)**,
  lowest die 97.56 % (bp_multi d0). With a 98 % floor: 35.9 %, 1.43 GE; with 97 %: 27.7 %, 1.24 GE.
  Ariane136 d0 takes 0.5 %; aes d0, ariane133 d1, ariane136 d1, ibex, swerv and swerv_wrapper d1 take 1 %; the
  rest 2 %.
- Until 2026-12-14, 12 dies used an estimate (100 minus the loss against the flip-flop-rule run). Measured
  coverage came out 0.02-0.24 points below it, because the flip-flop-rule run itself is at 99.93-100 %, not 100.
  aes d0 (97.46 %) and swerv_wrapper d1 (97.47 %) then miss the floor at 2 % and drop to 1 %: 28.1 % -> 28.4 %
  of taps, same 1.25 GE.
- Caveats: 2 % is the top of the sweep, so dies picking it may allow more; jpeg d1 still keeps 69 % of taps at 2 %.

## Baselines: NodeRank ranking and full wrapper (2026-12-14)

Same 24 dies, same fault samples, test coverage against the undivided design (`run_base_fs.sh`,
`ceil_res/base_vs_ceiling.jsonl`, status `scale_res/base.status`, 96 runs, none failed).

- **NodeRank** (Chaudhuri, Banerjee, Chakrabarty, ATS 2020; `scale.py --tap-drop N --tap-rank noderank`): drops
  exactly as many kept taps as rule 3 did at F = 0.5, 1, 2 %, chosen by lowest error-flow score instead of
  fewest private nodes. Equal tap count, so equal area.
- **Full wrapper** (`--full-wrapper`): a dedicated control and observation cell on every cross-die signal.

| Budget | Rule 3, mean / lowest | NodeRank, mean / lowest | Rule 3 minus NodeRank, range | Rule 3 better / NodeRank better / tie (±0.05) |
|---|---|---|---|---|
| 0.5 % | 99.46 / 99.32 | 99.42 / 99.15 | -0.21 .. +0.25 | 10 / 3 / 11 |
| 1 % | 98.76 / 97.45 | 98.76 / 98.23 | -0.78 .. +0.36 | 10 / 4 / 10 |
| 2 % | 97.45 / 95.50 | 97.50 / 96.34 | -1.14 .. +0.66 | 6 / 9 / 9 |

| Per-die budget | Rule 3 | NodeRank |
|---|---|---|
| floor 97.5 %: taps kept, TG GE per signal | 28.4 %, 1.40 GE | 28.1 %, 1.40 GE |
| floor 98 % | 35.9 %, 1.58 GE | 35.7 %, 1.57 GE |

| Scheme | Mean test coverage | Lowest | Area per signal (TG) |
|---|---|---|---|
| Full wrapper (every signal, dedicated cells) | 99.97 % | 99.35 % (bp_be d0) | 5.3 GE with the papers' MUX, 3.05 GE with TG + XOR |
| Rules 1 + 2 (60 % of taps, shared cells) | 99.98 % | 99.88 % | 2.14 GE |
| Per-die budget (28 % of taps) | – | 97.56 % | 1.40 GE |

- **Rule 3's ranking is no better than NodeRank's.** Mean difference 0.00-0.05 points; each wins on some dies.
  At 2 % NodeRank has the better worst case (96.34 against 95.50, ibex d1) and 7 dies below 97.5 % against 9.
  The per-die budget comes out the same (28.1 % against 28.4 % of taps). The private-node count is a cheap
  structural score, not a better one; the per-die choice of F does the work, whichever ranking feeds it.
- **Rules 1 + 2 lose nothing against a full wrapper**: 99.98 % against 99.97 % mean, at 60 % of the taps and with
  shared cells. On 23 dies the two are within 0.1 points.
- Caveat: on bp_be d0 the full-wrapper run misses 673 sampled stem faults on die inputs (flip-flop outputs and
  chip inputs feeding same-die logic, not cross-die nets) that the structural runs detect. Cause not found; it
  looks like a grading artefact of the wrapper run, and it is the only die where the wrapper scores below 99.9 %.

## Cost

Per cross-die signal, from `timing/area_study.md` (sky130 GE): the injector is 1.3 GE (einvn_0) or 0.75 GE
(4-bit transmission-gate cell, drawn 2026-12-14 in `layout/`; estimated at 0.6 before), and each observed signal adds an XOR leaf of 2.3 GE.

| Injector | All taps | Flip-flop rule (60 %) | 1 % budget (36 %) | Per-die budget (28 %) |
|---|---|---|---|---|
| einvn_0 | 3.6 GE | 2.7 GE | 2.1 GE | 1.95 GE |
| Transmission gate, 4-bit cell | 3.05 GE | 2.1 GE | 1.6 GE | 1.40 GE |

At 500 k cross-die signals against 5 M GE of logic, 1 GE per signal is 10 % of the logic: the per-die budget
lands at 14.0 % (TG) or 19.5 % (einvn_0), down from 30.5 % and 36 % with every net tapped. Against the break-even
target (overhead below 1 - die yield, about 10-15 % at 85-90 % yield) only the TG injector fits, and only near
the top: at 14.0 % it pays off only while die yield is below about 86 % (break-even 14.8 % at 85 %, 10.0 % at
90 %).


**Correction (2026-12-15): dedicated scan cells were not counted.** The figures above count the injector and the
tap XOR leaf only. Where disjoint-cone sharing finds no existing scan cell, a new dedicated scan cell is added
(control or observation). At the per-die budget that is 3,711 cells over 24 dies (113,504 cross-die signals),
at about 7 GE each (sky130 `sdfxtp_1`, 26.3 um2): +0.23 GE per signal.

**Single area model (2026-12-15, `area_model.py` -> `am64.jsonl`; the source for README, limitations and
matrix_results).** It recomputes each die's taps and its new control and observation cells with the same random
sequence as `scale.py` and checks both against the stuck-at run (all 24 dies equal). Pooled over 113,504 cross-die
signals: TG injectors 0.696 (0.75 GE on each of the 105,368 *inbound* nets; flip-flop D inputs fed from the other
die need none for stuck-at, scan loads those flip-flops) + XOR leaves 0.664 (2.34 GE x 32,197 taps) + dedicated
scan cells 0.229 (2,957 control + 754 observation, 7 GE) = **1.59 GE per signal, 15.9 % of logic** at 5 M gates /
500 k signals. einvn_0 instead of the TG cell: 2.10 GE, 21.0 %. The earlier 1.63 GE charged an injector to every
outbound net (+0.05) and rounded the XOR leaf to 2.3 GE.

## Related methods

- Choosing where to observe is observation-point selection, as in test point insertion (Touba and McCluskey,
  VTS 1996); here the candidates are limited to the outbound bond nets. Wrapper-cell reduction for pre-bond test
  (Agrawal and Chakrabarty, ITC 2013; Ho et al., SOCC 2019) shares cells but taps every outbound net.
- That a stuck net on a scan flip-flop's output is caught by the scan chain (flush) test is standard
  (Bushnell and Agrawal, *Essentials of Electronic Testing*, 2000); whether it applies depends on the scan cell.
