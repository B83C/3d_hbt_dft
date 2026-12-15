# Testability-aware partitioning (2026-12-14)

**Prior work (read 2026-12-15).** Kumar, Reddy, Pomeranz and Becker partition gate-level netlists to cut pre-bond
DFT cost: DATE 2011 (hyperedge weight 1 for nets driven by a flip-flop, w = 10 for the rest; cone-disjoint
flip-flop sharing), ISQED 2012 (`prebond-papers/18-*`, multi-objective with TSV cost, same weights after
"extensive experimentation"), ISOCC 2012 (adds timing). Their DFT cost: every cross-die node not driven by a
flip-flop needs an extra scan cell, one at each end if neither is a flip-flop; no reachability argument, so every
such cut net counts. TSV stacks, cuts of hundreds to about a thousand nets, 1 % imbalance. Panth, Samadi and
Lim (`prebond-papers/06-*`) estimate test-access TSVs during partitioning, not observation points. OpenAlex lists
9 papers citing DATE 2011; none extends the cost model. **Stage A below is their method** (with w = 2-16);
stage B (refinement on the exact rule-1 objective) and the dense gate-level setting are the difference.

Question: does the way a design is split into two dies change the DFT it needs, beyond the number of cross-die
nets? Rule 1 makes the tap count exact for any split (the outbound nets with no observation point downstream),
so it can be measured per partition without ATPG.

## Stage A: KaHyPar with flip-flop-output nets cheap to cut

`part_kp.py`, `run_part_fs.sh`, rows `part_res/stageA.jsonl` (341 unique rows; an accidental second copy of the
job wrote duplicate rows for ibex and aes, which are identical and dropped when read). Cell-level hypergraph
(a flip-flop is one vertex), KaHyPar km1 preset, eps 3 %, k = 64 or 256 blocks assigned to two dies by size.
Net weight 1 for nets driven by a scan flip-flop Q (rule 2 makes them free to observe), w for all others; 5
seeds. DFT area = 0.75 GE per cross-die net (TG injector) + 2.3 GE per tap (rules 1 + 2).

| Setting | Median DFT area change vs unweighted | Range | Designs improved |
|---|---|---|---|
| k = 64, w = 4 | -4.8 % | -22.8 .. +4.0 % | 9 / 11 |
| k = 256, w = 4 | -0.9 % | -16.9 .. +5.8 % | 8 / 11 |
| k = 64, w = 16 | +8.6 % | -18.8 .. +33.1 % | 4 / 11 |
| k = 256, w = 16 | +1.0 % | -17.8 .. +23.2 % | 5 / 11 |

- Taps always fall (10-48 % at w = 4), but cross-die nets rise (up to +26 %), and each needs an injector, which
  eats most of the gain. w = 16 overshoots. Best cases: jpeg -17 to -23 %, bp -10 to -17 %, swerv_wrapper -9 %.
- Seed spread is small next to these effects (taps ± 2-8 %).
- The weight is only a proxy. The right objective is the DFT area itself, 0.75 x cut + 2.3 x taps, where a cut
  net costs 2.3 more only if it ends up sink-most; at 25-45 % sink-most that suggests w of about 2.

## Stage A2: weights 2 and 3 (`run_part2_fs.sh`, `part_res/stageA2.jsonl`)

| Setting | Median DFT area change | Mean | Range | Designs improved |
|---|---|---|---|---|
| k = 64, w = 2 | -5.1 % | -6.1 % | -23.0 .. +2.3 % | 9 / 11 |
| k = 256, w = 2 | -5.9 % | -6.2 % | -17.7 .. +2.1 % | 10 / 11 |
| k = 64, w = 3 | -3.5 % | -4.7 % | -22.2 .. +7.3 % | 9 / 11 |
| k = 256, w = 3 | -3.8 % | -5.7 % | -21.1 .. +1.1 % | 10 / 11 |

- w = 2, the value the cost model predicts, is best: about -5 to -6 % DFT area, never more than +2.3 % worse.
- Still a proxy and still placement-blind. Next: a refinement pass on the exact objective (move cells while
  0.75 x cut + 2.3 x sink-most taps falls), and a wire-length proxy so the comparison is fair.
- Caveat: KaHyPar ignores placement and timing. The placer's own splits need 37-61 % taps, more than any
  KaHyPar split here, but they optimise wire length and timing, which these do not. No wire-length or timing
  proxy yet.

## Stage B: refinement on the exact objective (`part_refine.py`, `run_partB_fs.sh`, `part_res/stageB.jsonl`)

Start from a KaHyPar split (k = 256, w = 1 or 2, seeds 1-3). Each round: the cell driving each tap net is a
candidate to move to the other die; candidates that do not increase the cut (net pin counts) move in a batch
within the 3 % balance; the exact objective (0.75 x cross-die nets + 2.3 x taps of rules 1 + 2, recomputed with
SparseDie) decides whether the batch stays, else the batch size halves. Up to 30 rounds; 0.3 s per round on ibex.

| Design | Plain KaHyPar (w = 1), GE | w = 1 + refine | w = 2 + refine | Change, w = 2 + refine |
|---|---|---|---|---|
| aes | 3,744 | 2,979 | 2,847 | -24.0 % |
| ariane133 | 14,170 | 12,636 | 12,264 | -13.5 % |
| ariane136 | 15,387 | 13,934 | 12,644 | -17.8 % |
| bp_be | 5,545 | 5,160 | 5,321 | -4.1 % |
| bp_fe | 3,892 | 3,520 | 3,569 | -8.3 % |
| bp_multi | 15,270 | 14,029 | 13,338 | -12.6 % |
| bp | 18,877 | 18,301 | 16,747 | -11.3 % |
| ibex | 3,144 | 2,670 | 2,600 | -17.3 % |
| jpeg | 5,820 | 5,041 | 4,208 | -27.7 % |
| swerv | 10,772 | 9,681 | 9,149 | -15.1 % |
| swerv_wrapper | 14,323 | 12,502 | 12,459 | -13.0 % |

- **Median -13.5 % DFT area (w = 2 + refine), every design better (-4.1 .. -27.7 %)**; -10.1 % from w = 1. The
  refinement alone gives a median -9.3 %. It also lowers the cut (-0.6 .. -6.3 %), since it only takes moves that
  do not raise it, so fewer bonds as well.
- Still placement-blind: no wire-length or timing term yet. That is the main caveat before any claim.

## Against Kumar et al. (w = 10), k = 256 (`run_part10_fs.sh`, `run_partB10_fs.sh`, `part_res/stage*10.*`)

| Design | Plain min-cut, GE | Kumar w = 10 | Ours (w = 2 + refine) | Ours vs Kumar |
|---|---|---|---|---|
| aes | 3,744 | 3,520 | 2,847 | -19.1 % |
| ariane133 | 14,170 | 15,341 | 12,264 | -20.1 % |
| ariane136 | 15,387 | 16,850 | 12,644 | -25.0 % |
| bp_be | 5,545 | 6,888 | 5,321 | -22.8 % |
| bp_fe | 3,892 | 4,209 | 3,569 | -15.2 % |
| bp_multi | 15,270 | 15,325 | 13,338 | -13.0 % |
| bp | 18,877 | 16,595 | 16,747 | +0.9 % |
| ibex | 3,144 | 3,021 | 2,600 | -14.0 % |
| jpeg | 5,820 | 4,603 | 4,208 | -8.6 % |
| swerv | 10,772 | 10,596 | 9,149 | -13.7 % |
| swerv_wrapper | 14,323 | 14,220 | 12,459 | -12.4 % |

- At dense cuts Kumar's weighting is a wash against plain min-cut (median -0.7 %, -20.9 .. +24.2 %) and
  raises the cut by up to 50 % (ariane, bp: +25 .. +50 %), so more bonds.
- Ours is a median 14.0 % below Kumar (10 of 11 better). Refining from Kumar's split also helps: -6.9 % median,
  all 11 better.
- Fairness: all columns are costed with our model (0.75 GE per cross-die net + 2.3 GE per rule 1 + 2 tap).
  Under Kumar's own model (a cell for every cut net not driven by a flip-flop) the ranking may differ; their
  method optimises that model, not ours. Dedicated scan cells are not in this objective. Placement-blind.

## Re-cost with dedicated scan cells and under Kumar's own model (`part_recost.py`, `run_recost_fs.sh`, `part_res/recost.jsonl`)

Splits regenerated (k = 256, seeds 1-3; min-cut w = 1, Kumar w = 10, ours w = 2 + 30 rounds of refinement) and
costed three ways: our objective (0.75 x cut + 2.3 x rule 1 + 2 taps); the same plus 7 GE per dedicated scan cell
after disjoint-cone sharing; and Kumar's own model (one scan cell per cut-net end not at a flip-flop, no sharing).

| Ours vs Kumar w = 10 | Median | Range | Designs better |
|---|---|---|---|
| Objective only | -14.8 % | -24.8 .. -0.5 % | 11 / 11 |
| With dedicated scan cells | -14.8 % | -23.7 .. +0.8 % | 10 / 11 (bp +0.8 %) |
| Kumar's own model (cells) | -9.2 % | -19.6 .. -3.3 % | 11 / 11 |

- Including dedicated cells does not change the ranking. They add 1-40 % on top of the objective for our splits
  (ariane 37-40 %, bp_multi 25 %, most others 1-7 %), so a next objective should count them.
- Ours wins under Kumar's own model too, because the refinement also lowers the cut.
- Values differ slightly from the stage A/B tables above (seeds 1-3 regenerated, not 1-5). Still placement-blind.
