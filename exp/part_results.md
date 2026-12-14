# Testability-aware partitioning (2026-12-14)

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
