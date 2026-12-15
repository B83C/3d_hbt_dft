# Abstract numbers (2026-12-15)

Headline design: **bp_quad** (Open3DBench cadb0013, logic-on-logic, NanGate45): 1.17 M cells, 3.47 M NAND2
equivalents, 2 dies, 51,697 cross-die signals (0.015 per gate on the placer's split), 53,139 hybrid-bond terminals in the DEF. Every number below has a source file; the caveats column says what must go with it.

## bp_quad (largest open logic-on-logic placement)

| Claim | Number | Source | Caveat |
|---|---|---|---|
| Stuck-at test coverage, relative to the undivided design | 97.69 % / 97.83 % (dies 0 / 1) | `ceil_res/tb_vs_ceiling.jsonl` (tb02) | relative ("test coverage"); 100 k sampled faults; our ATPG (Quaigh fork) |
| ... with matrix observation of every rule 1 + 2 tap | 99.98 % / 99.99 % | `ceil_res/tb_vs_ceiling.jsonl` (ffc) | same |
| At-speed (launch-on-capture) relative coverage, full recipe | 98.1 % / 97.5 % | `tf_res/o3d/corrected/table.txt` | 1,000 sampled sites; launch-capable cells estimated at 2.5 GE |
| DFT area, ours (XOR taps) | 1.57 GE per signal, **2.34 % of bp_quad's logic** | `scale_test/bpq_headline.json` | sky130-based GE for DFT cells vs NanGate45 NAND2 equivalents for the design |
| DFT area, ours (matrix observation, same coverage) | 1.19 GE per signal, **1.77 %** | same | stuck-at only (static readout) |
| DFT area, series-MUX reuse (Agrawal/Ho/Kumar DFT) | 5.35 GE per signal, 7.97 % | same | same coverage assumed (observes every outbound net) |
| DFT area, full wrapper | 16.7 GE per signal, 24.8 % | same | measured coverage 100 % / 100 % (`ceil_res/base_vs_ceiling.jsonl`) |
| Delay added to a functional cross-die net | +2.1 / +3.3 ps (TG injector, tt / ss); +1.9 / +2.8 ps (matrix read port) | `spice/README.md`, `matrix_results.md` | SPICE on one net, sky130; no P&R with the DFT |
| Series-MUX scheme delay | one MUX per die crossing; paths cross up to 13 times (mean 3.1) on bp_quad | `scale_test/bpq_headline.json` | 38-54 % of the clock period measured on other placements (`timing/README.md`) |
| Taps needed (rule 1, exact minimum) | 35,184 of 51,697 outbound nets (68 %); 14,771 (29 %) at the per-die budget | `am64.jsonl` | rule 1 is a structural guarantee; the budget trades 2.2 points of coverage |

## Across all 24 dies (12 designs) and across cut density

| Claim | Number | Source |
|---|---|---|
| Stuck-at relative coverage, every die | >= 97.56 % (per-die budget) | `obs_results.md` |
| Area extrapolated to the target (5 M gates, 500 k signals) | 15.9 % (XOR), 12.4 % (matrix, same coverage) | `area_model.py` -> `am64.jsonl` |
| At-speed relative coverage, full recipe | median 98.2 %, lowest 96.4 % | `tf_res/o3d/README.md` |
| Coverage vs cut density (module-like to gate-level, 5 designs) | stuck-at 97.8-99.7 %, at-speed 96.7-99.4 % at every density | `gran_results.md` |
| Testability-aware partitioning vs Kumar et al. | -14.8 % DFT area (10/11 designs), -9.2 % under Kumar's own model (11/11) | `part_results.md` |
| Sharing reach (locality knee) | 50-200 um (50-200x a 1 um bond pitch); coverage independent of reach | `locality_results.md` |
| Scale | flow runs on a 7.5 M-gate die (bp_quad x 4 tiled) in 30 min, 12.4 GB | `scale_test/README.md` |

## Must not be claimed

- The target scale (5 M gates, 500 k cross-die signals) is not demonstrated on a real design; no public 3D design
  exists at that scale. bp_quad's split is about 7x sparser than the target ratio; the 15.9 % / 12.4 % figures are
  the per-signal costs extrapolated.
- Matrix observation and addressable test access are prior art (CrossCheck, ITC 1989; random-access scan). Ours: the
  node-on-gate read port, rule-1 tap selection, the pre-bond use with measured cost.
- Weighted partitioning toward flip-flop nets is Kumar et al.'s; ours is the exact rule-1 objective and refinement,
  and it is placement-blind.
- No commercial-ATPG cross-check, no routed design with the DFT, no wafer-to-wafer yield model, no test-access
  (probe-pad) cost (`limitations.md`).

## Abstract-ready sentence (draft)

On bp_quad, a 1.17 M-cell logic-on-logic hybrid-bonded design with 51.7 k cross-die signals, a structural tap rule
plus off-path transmission-gate injectors gives 97.7-97.8 % pre-bond stuck-at test coverage per die for 2.34 % of the
design's logic area and about 2-3 ps per crossing, against 8.0 % (series-MUX reuse, one MUX per crossing) and
24.8 % (full wrapper); matrix readout of the taps lowers it to 1.77 %, or raises coverage to 99.98 % at the same
area.
