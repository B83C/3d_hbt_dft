# At-speed sanity checks (2026-12-14), before any at-speed table is used

1000 sampled sites per die, same sample in every mode (asserted by `tfcmp.py`). Sites are die gates and die
inputs, never the cut inputs themselves.

**Dies that beat the undivided design.** Rerun of the undivided design on only the die-only faults, conflict
limit 1,000,000 instead of 10,000 (`tf_loc.py --sites-file ... --limit 1000000`):

| Die | Die-only faults | Caught undivided at 100x effort | Proven untestable undivided (0 aborted) |
|---|---|---|---|
| swerv_wrapper d1 (93.2 vs 82.3 %) | 239 | 1 | 238 |
| ariane133 d1, launch upper bound (87.0 vs 82.5 %) | 137 | 50 | 87 |

- swerv_wrapper d1: real. Injectors control cut nets in ways one functional (launch-on-capture) cycle cannot;
  170 of 176 die-only sites are downstream of an inbound net (80 % of all die gates are), `tfwhy.py`.
- ariane133 d1: 2.5 points of the gap were the undivided run hitting the conflict limit (82.45 -> 84.95 %);
  2.1 points are real. The original runs did not record aborts; `tf_loc.py` now does.
- Consequence: report relative coverage, as for stuck-at (detected on the die and undivided / detected
  undivided, `tfrel.py`), against an undivided reference run with a higher conflict limit.

**jpeg d0 (64.0 vs 77.7 %).** Not shared-cell correlation: q = 1 (no sharing) gives 66.6 %. It is rule 2:

| jpeg d0, with flip-flop D injectors and flip-flop-only sharing | TF coverage |
|---|---|
| undivided | 77.7 % |
| rule 1 only, no budget | 78.0 % |
| rule 1 + 2 % budget, rule 2 off | 76.9 % |
| rules 1 + 2, no budget | 66.1 % |
| rules 1 + 2 + 2 % budget | 64.0 % |
| every outbound net tapped | 78.0 % (100 % relative) |

Rule 2 drops taps on nets a flip-flop Q drives across the die, because the scan chain observes them; that holds
for stuck-at only. A transition on such a net needs an at-speed observation point. On jpeg d0 rule 2 removes
about two thirds of the taps; on other dies 0-2 %.

**At-speed recipe**: injectors on flip-flop D inputs fed from the other die (`--ffd-inject`), inbound nets share
only flip-flops (`--share-ff-only`), dedicated test cells can launch a second value (`--launch`), rule 2 off
(`--no-ff-chain`).
