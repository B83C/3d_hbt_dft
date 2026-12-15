# At-speed (launch-on-capture transition) coverage on 24 Open3DBench dies (2026-12-15)

Tool: `tf_loc.py` (two-frame unrolling, each transition fault a stuck-at target for Quaigh, graded independently
with FaultSim). 1000 sampled stem sites per die (die gates and die inputs), same sample in every mode.
Checks behind the method: `checks/README.md`.

**Metric: relative coverage**, as for stuck-at: transition faults detected on the pre-bond die and in the
undivided design, over those detected in the undivided design. The undivided reference runs at conflict limit
100,000 (`*_full_hi`; 0-2 targets aborted per die). Raw rows `corrected/runs.jsonl`, table
`corrected/table.txt` (`tfrel2.py`), scripts `run_tf2_wn1.sh`.

**At-speed recipe**, on top of the stuck-at scheme at each die's per-die tap budget:
1. Injectors on flip-flop D inputs fed from the other die (`--ffd-inject`).
2. Inbound nets share only flip-flop scan cells, which launch at capture (`--share-ff-only`).
3. Rule 2 off (`--no-ff-chain`): the scan chain observes flip-flop outputs crossing the die for stuck-at only.
4. Dedicated control cells can apply a second value (`--launch`), for dies short of flip-flops.

| | Median | Lowest | Dies >= 97 % | Dies >= 95 % |
|---|---|---|---|---|
| Stuck-at scheme as is (`../o3d_tf*`, earlier pass, 10k reference) | 88.1 % | 0 % | 1 / 23 | – |
| Recipe 1-3 | 97.7 % | 0 % (jpeg d1) | 14 / 24 | 21 / 24 |
| Recipe 1-4 | **98.2 %** | **96.4 %** | **20 / 24** | **24 / 24** |

- jpeg d1 has no flip-flops (176 k gates, all inputs from die 0): without 4 nothing can launch (0 %); with it 96.4 %.
- ariane133 d1 needs 4 too: 66.3 -> 96.8 %.
- Below 97 % with the full recipe: jpeg d1 96.4, bp_tcad25 d0 96.5, bp_multi d1 96.7, ariane133 d1 96.8.
- Absolute numbers of the undivided design are 65-98 %: these are the share of sampled faults Quaigh can test
  under launch-on-capture at all.

## Area of the at-speed additions (`tfarea.py`, `tf_area.jsonl`), 113,504 cross-die nets over 24 dies

| Addition | Count | GE per cross-die signal |
|---|---|---|
| Taps without rule 2 (per-die budget): 28.4 -> 32.1 % of outbound nets; almost all on jpeg d0 | +4,182 taps | +0.085 |
| Injectors on flip-flop D inputs from the other die | 12,350 | +0.082 |
| Flip-flop-only sharing: more dedicated cells | +51 | ~0 |
| Launch capability on dedicated control cells (estimate: a toggle/hold mux, about 2.5 GE each, on top of the cell) | 3,008 cells | ~+0.07 |

Total about +0.24 GE per signal on top of the stuck-at scheme. **Corrected 2026-12-15:** the stuck-at scheme itself
is 1.59 GE, not 1.40 GE, once its 3,711 dedicated scan cells (about 7 GE each, sky130 `sdfxtp_1`) are counted
(single model, `../../area_model.py`, `../../obs_results.md` Cost). At-speed total: about 1.82 GE per signal,
18.2 % of logic, above the 10-15 % budget. Matrix observation does not help here: it is static and cannot observe
transition faults, so at-speed observation stays on XOR taps and scan cells. Which cell costs what: 7 GE is the dedicated scan cell itself (needed for stuck-at too); 2.5 GE is the
extra to make a dedicated control cell launch-capable (at-speed only). The 2.5 GE is an estimate, not a drawn cell.
