# Timing cost of pre-bond control and observation primitives (sky130, OpenSTA)

Question: how much post-bond delay does each pre-bond DFT primitive add to one cross-die path?
Run on g7 inside the Difetto/LibreLane Nix shell, sky130_fd_sc_hd typical corner (tt, 25 °C, 1.8 V).

Path: launch flop on die A, NAND2, driver, hybrid-bond (HB) net, NAND2 and INV on die B, capture flop.
The HB net carries a lumped 1, 5 or 20 fF for pad and via. Each variant is in its functional
(post-bond) configuration, with test selects held by case analysis.

| Variant | Used by | Structure on the HB path |
| --- | --- | --- |
| mux | control reuse, papers 11 and 13 | MUX2 in series before the receiver |
| wrapper | dedicated wrapper cell | MUX2 in series plus a boundary flop on the net |
| xortap | observation reuse, papers 11 and 13 | HB net also drives one XOR2 input |
| tri | candidate | disabled tri-state buffer (ebufn_1) on the HB net |
| tri_einv | candidate | disabled smallest inverting tri-state (einvn_0) |
| tri_xor | candidate, both dies' needs | tri on the receiving side plus xortap on the sending side |

A disabled tri-state is modelled as its output-pin capacitance (2.26 fF for ebufn_1, 1.455 fF for
einvn_0). OpenSTA wrongly treats a second, disabled driver as a parallel driver and reports a speed-up.

## Result with a buf_2 driver

| Variant | Added delay, 1 fF | 5 fF | 20 fF | Added area (µm²) |
| --- | --- | --- | --- | --- |
| mux | 274 ps | 274 ps | 271 ps | 11.3 |
| wrapper | 282 ps | 279 ps | 275 ps | 31.3 |
| xortap | 16 ps | 15 ps | 12 ps | 8.8 |
| tri | 9 ps | 8 ps | 6 ps | 10.0 |
| tri_einv | 6 ps | 5 ps | 4 ps | 5.0 |
| tri_xor | 24 ps | 22 ps | 18 ps | 18.8 |

The base path is about 0.5 ns, so the series MUX adds roughly 55 % to it. A tri-state injector adds
1–2 %. Full table for buf_1, buf_2 and buf_4 drivers: `prim_table.md`.

## Takeaways

- Load-only primitives cost 30–60 times less delay than a series MUX. The tri-state injector on the
  receiving side and the XOR tap on the sending side together cost under 25 ps.
- Area is similar per signal, about 5–11 µm². The win is timing, not area.
- Sharing one scan cell among q signals adds q injector inputs to that cell's output. That load is on the
  test path only, not on any functional path, because the injector input is not on the HB net.

## Open risks for the tri-state idea

- Contention. A wrong test-enable post-bond fights the real driver. Test-enable must be forced inactive
  in mission mode, for example by a bond-detect or fuse.
- Leakage of the disabled driver, and extra capacitance on dense HB nets at advanced nodes.
- Pre-bond, the injector must drive the floating HB pad plus receivers. That is a slow test-clock path and easy.
- Only the typical corner is checked here. Repeat at slow corners.

# Chip-level cost on ITC99 b20 (sky130, OpenSTA + OpenROAD repair)

Script: `chip_sta.py` (map, partition, build variants, STA), `repair.tcl` and `repair_all.sh` (timing repair).
Raw rows: `chip_b20.jsonl` (unrepaired) and `repair_b20.jsonl` (repaired).

Flow:
1. b20 sequential netlist mapped to sky130_fd_sc_hd by Yosys and ABC with a 3 ns delay target. That gives
   5429 cells and 490 flops.
2. KaHyPar splits the mapped netlist into k blocks, assigned to two dies. k=16 is near the papers' density.
   k=1024 gives about 0.09 cross-die nets per original ITC99 gate, near the target density.
3. Each cross-die net carries 5 fF of bond capacitance. DFT is added on every cross-die net:
   control on the receiving side, observation on the sending side, or both.
4. "Unrepaired" is plain STA. "Repaired" runs OpenROAD `repair_design` and `repair_timing` toward a 6 ns
   target on each variant separately and reports the period reached. Repair can only resize gates here, because
   buffering needs placement.
5. A disabled tri-state is modelled as 2.26 fF on the net. Its cell area of 10 µm² is added by hand.


**b20_k16**: 458 cross-die nets. The base critical path crosses the bond 9 times in 34 stages.

| Scheme | Min period, unrepaired | Min period, repaired | Period increase | Area, repaired | Area increase |
|---|---|---|---|---|---|
| No DFT | 13.11 ns | 10.04 ns | +0.0 % | 42,476 µm² | +0.0 % |
| Control: tri-state injector | 13.36 ns | 10.23 ns | +1.8 % | 47,080 µm² | +10.8 % |
| Control: series MUX | 13.98 ns | 11.50 ns | +14.6 % | 47,678 µm² | +12.2 % |
| Observe: buffer tap | 13.35 ns | 10.12 ns | +0.8 % | 44,690 µm² | +5.2 % |
| Observe: XOR tap | 13.60 ns | 10.39 ns | +3.4 % | 46,870 µm² | +10.3 % |
| Tri-state + buffer tap | 13.60 ns | 10.39 ns | +3.4 % | 48,938 µm² | +15.2 % |
| MUX + XOR (papers 11/13) | 14.49 ns | 11.65 ns | +16.0 % | 52,474 µm² | +23.5 % |

**b20_k1024**: 1724 cross-die nets. The base critical path crosses the bond 24 times in 34 stages.

| Scheme | Min period, unrepaired | Min period, repaired | Period increase | Area, repaired | Area increase |
|---|---|---|---|---|---|
| No DFT | 14.57 ns | 10.59 ns | +0.0 % | 43,409 µm² | +0.0 % |
| Control: tri-state injector | 15.47 ns | 10.94 ns | +3.3 % | 61,190 µm² | +41.0 % |
| Control: series MUX | 16.48 ns | 14.32 ns | +35.3 % | 61,802 µm² | +42.4 % |
| Observe: buffer tap | 15.42 ns | 10.88 ns | +2.8 % | 50,445 µm² | +16.2 % |
| Observe: XOR tap | 16.33 ns | 11.20 ns | +5.7 % | 59,591 µm² | +37.3 % |
| Tri-state + buffer tap | 16.31 ns | 11.19 ns | +5.7 % | 67,755 µm² | +56.1 % |
| MUX + XOR (papers 11/13) | 18.21 ns | 14.83 ns | +40.1 % | 79,033 µm² | +82.1 % |

## Takeaways

- **Bond crossings multiply the cost.** The critical path crosses the bond 9 times at k=16 and 24 times
  at k=1024. Any per-crossing penalty is paid that many times.
- **Series MUX control cannot be repaired away.** After repair, MUX control still costs 15 % of the clock
  period at k=16 and 35 % at k=1024. The paper-11/13 scheme with MUX control and XOR observation costs
  16 % and 40 %.
- **Load-only control is mostly absorbed.** After repair, the tri-state injector costs 1.8 % and 3.3 %.
  A buffer tap for observation costs 0.8 % and 2.8 %.
- **Combined, the proposed scheme costs 3.4 % and 5.7 % of the period**, against 16 % and 40 % for the
  papers' scheme. That is about 5–7 times less timing cost.
- **Area is the next bottleneck.** Any per-signal cell costs area. At k=1024 the tri-state alone adds 41 %,
  about the same as a MUX, because sky130's smallest tri-state is as big as a MUX2. The buffer tap for
  observation adds 16 %, versus 37 % for XOR taps.

## Caveats

- No placement, so no wire RC and no buffer insertion. Absolute periods are pessimistic.
- Typical corner only. One design, one seed.
- The tri-state is a load model. Leakage and contention protection are not modelled.
- The XOR tree behind the buffer taps, and the scan cells that drive the tri-states, are off the functional
  path and are not counted.

## Next steps suggested by this

- Shrink the injector: einvn_0 is 5 µm², half of ebufn_1. A custom transmission-gate cell would be smaller still.
- Put the injector inside the bond-pad cell, so each pad carries its own tiny test driver.
- Repeat with placement in the LibreLane flow, and at slow corners, on b17 and b22.


# Placed timing on b17, b20, b22 (wn, sky130, OpenROAD placement + repair)

Scripts: `gen_variants.sh` (variant netlists, needs KaHyPar), `placed.tcl`, `run_placed.sh`.
Raw rows: `placed_results.jsonl`. Per-design tables: `placed_table.md`.

Flow per variant:
1. Floorplan at 40 % utilization, random pin placement, then global placement.
2. Wire RC estimated from placement, using the metal 2 layer RC.
3. `repair_design`, then `repair_timing` toward an aggressive target: 6 ns at tt, 12 ns at ss.
4. Detailed placement, then STA.

Corners are typical (tt, 25 °C, 1.8 V) and slow (ss, 100 °C, 1.6 V). k=16 is near the papers' density.
k=1024 is near the problem's target of about 0.1 cross-die nets per gate.

Both dies are placed in one plane, so each cross-die net is a short wire plus the 5 fF bond load. The clock is
ideal, with no clock-tree synthesis. Both choices apply equally to every variant.

## Average over b17, b20, b22

| Density | Corner | Scheme | Mean period change | Range | Mean area change |
|---|---|---|---|---|---|
| k=16 | tt_025C_1v80 | MUX + XOR (papers 11/13) | +13.0 % | +5.7 to +18.1 % | +15.5 % |
| k=16 | tt_025C_1v80 | Tri-state + buffer tap | +1.7 % | +0.4 to +4.0 % | +13.4 % |
| k=16 | tt_025C_1v80 | Small tri-state + buffer tap | +0.2 % | -0.8 to +1.9 % | +8.4 % |
| k=16 | tt_025C_1v80 | Control: series MUX | +11.7 % | +5.2 to +15.5 % | +6.9 % |
| k=16 | tt_025C_1v80 | Control: tri-state | +0.9 % | -0.0 to +1.5 % | +8.5 % |
| k=16 | tt_025C_1v80 | Observe: XOR tap | +0.3 % | -1.5 to +2.2 % | +9.2 % |
| k=16 | tt_025C_1v80 | Observe: buffer tap | -0.2 % | -1.1 to +0.9 % | +3.7 % |
| k=16 | ss_100C_1v60 | MUX + XOR (papers 11/13) | +12.2 % | +4.2 to +19.3 % | +16.6 % |
| k=16 | ss_100C_1v60 | Tri-state + buffer tap | +0.1 % | -3.0 to +4.4 % | +13.5 % |
| k=16 | ss_100C_1v60 | Small tri-state + buffer tap | -0.1 % | -2.4 to +4.0 % | +10.2 % |
| k=16 | ss_100C_1v60 | Control: series MUX | +11.0 % | +3.7 to +17.6 % | +8.0 % |
| k=16 | ss_100C_1v60 | Control: tri-state | +0.1 % | -1.6 to +1.3 % | +9.3 % |
| k=16 | ss_100C_1v60 | Observe: XOR tap | +0.6 % | -2.5 to +3.5 % | +9.6 % |
| k=16 | ss_100C_1v60 | Observe: buffer tap | -1.8 % | -2.7 to -0.2 % | +4.7 % |
| k=1024 | tt_025C_1v80 | MUX + XOR (papers 11/13) | +43.5 % | +35.7 to +51.8 % | +68.0 % |
| k=1024 | tt_025C_1v80 | Tri-state + buffer tap | +5.8 % | +3.8 to +8.9 % | +46.8 % |
| k=1024 | tt_025C_1v80 | Small tri-state + buffer tap | +3.9 % | +3.3 to +5.1 % | +29.3 % |
| k=1024 | tt_025C_1v80 | Control: series MUX | +38.7 % | +34.0 to +46.6 % | +36.3 % |
| k=1024 | tt_025C_1v80 | Control: tri-state | +3.8 % | +2.9 to +5.4 % | +35.5 % |
| k=1024 | tt_025C_1v80 | Observe: XOR tap | +3.5 % | +1.6 to +5.6 % | +33.0 % |
| k=1024 | tt_025C_1v80 | Observe: buffer tap | +1.8 % | +0.9 to +2.7 % | +14.3 % |
| k=1024 | ss_100C_1v60 | MUX + XOR (papers 11/13) | +39.2 % | +31.8 to +44.5 % | +66.0 % |
| k=1024 | ss_100C_1v60 | Tri-state + buffer tap | +2.2 % | +1.3 to +3.8 % | +48.7 % |
| k=1024 | ss_100C_1v60 | Small tri-state + buffer tap | +1.9 % | +0.4 to +2.8 % | +31.1 % |
| k=1024 | ss_100C_1v60 | Control: series MUX | +35.8 % | +30.6 to +39.4 % | +34.9 % |
| k=1024 | ss_100C_1v60 | Control: tri-state | +0.9 % | -1.5 to +2.8 % | +35.3 % |
| k=1024 | ss_100C_1v60 | Observe: XOR tap | +1.2 % | -0.8 to +4.4 % | +33.7 % |
| k=1024 | ss_100C_1v60 | Observe: buffer tap | -0.8 % | -1.7 to +0.0 % | +13.1 % |


## Takeaways from placement

- **The timing claim survives placement and the slow corner.** At hybrid-bond density the papers' MUX + XOR
  scheme costs 39–44 % of the clock period. The small tri-state plus buffer tap costs 2–4 %, about 10–20 times less.
- **At the papers' density, load-only DFT is within noise.** Its period change is about 0 %, while MUX + XOR
  still costs 12–13 %.
- **Noise floor.** Several load-only variants come out up to 3 % faster than no DFT. That is run-to-run variation
  in placement and repair, so differences under about 3 % should not be read as real.
- **The series MUX is the whole problem.** MUX control alone accounts for 36–39 of the 39–44 points.
  Observation is cheap either way at 1–4 %.
- **Area is the remaining cost.** Correction, 2026-11-30: the area figures in the table above omit the XOR
  compaction leaf behind each buffer tap. With every DFT cell counted (`area_table.md`), the small tri-state
  plus buffer tap plus XOR leaf adds about 60 % at hybrid-bond density, against 66–68 % for MUX + XOR. The
  tri-state scheme wins on timing, not area. See `area_study.md` for the per-signal area model.

# Timing on real 3D placements (Open3DBench, NanGate45_3D, wn)

Script: `o3d_timing.tcl` (one variant), `run_o3d_timing.sh` (sweep). Raw rows: `o3d_timing.jsonl`.

Placements are Open3DBench's converted ICCAD contest outputs: ibex placed by `cadb1021`, aes by `cadb1051`.
The flow loads them with Open3DBench's own two-die technology files, liberty files, clock constraints and
layer RC, then estimates wire parasitics from placement. Hybrid-bond terminals (HBT_BOTIN, HBT_TOPIN) are
Open3DBench's ideal zero-delay cells.

DFT is added as real cells at every bond terminal's location:
- **MUX control (papers 11/13):** MUX2_X1 on the receiving die, after the terminal, with select held at functional.
- **Injector load:** an INV_X1 input (1.7 fF) on the net. This is conservative: the SPICE pass gate is about 0.5 fF.
- **Observation tap:** an XOR2_X1 input (2.2 fF) on the sending half of the net.

No resizing or repair is run. The numbers are the raw delay cost on the placement as given.

| Design | Cross-die nets | Clock | Min period, as placed | Bond crossings on critical path |
| --- | --- | --- | --- | --- |
| ibex | 1,599 | 2.20 ns | 2.147 ns | 5 |
| aes | 2,883 | 0.82 ns | 0.895 ns | 3 |

| Scheme | ibex period change | aes period change |
| --- | --- | --- |
| Injector load only | +0.6 % | +3.2 % |
| Observation XOR tap only | +1.6 % | +4.1 % |
| Injector + XOR tap (proposed) | +2.3 % | +8.3 % |
| MUX control only | +58.1 % | +112.8 % |
| MUX + XOR tap (papers 11/13) | +59.8 % | +118.0 % |

## Takeaways

- **On real contest placements the series MUX is far worse than on ITC99.** It costs 58 % of the clock period on
  ibex and 113 % on aes, because the design has slack only where the placer left it, and MUX delay is about a
  quarter of aes's 0.82 ns cycle.
- **The proposed scheme costs 2.3 % on ibex and 8.3 % on aes, before any repair.** The injector here is a
  conservative 1.7 fF load; the SPICE pass gate is about a third of that.
- **Observation now costs more than control.** The XOR leaf input (2.2 fF) is the larger load. A buffered tap,
  or a smaller compaction cell, would lower it further.
- **aes is the hard case.** At 0.22 cross-die nets per cell and a 0.82 ns clock, every femtofarad on a
  critical crossing shows. Timing repair, which the ITC99 runs showed absorbs most load-only cost, is the next check.

## After bounded timing repair (real 3D placements)

OpenROAD's full `repair_timing` stalled at its first iteration for three hours on these placements. A bounded repair
does run: `repair_design`, then `repair_timing -sequence "sizeup,swap" -max_passes 200`, without legalization, since
the 3D placement keeps both dies in one plane. Each variant is repaired on its own. ibex without MUXes already meets its
2.2 ns clock, so repair leaves it unchanged. Raw rows: `o3d_fastrepair.jsonl`.

| Scheme | aes min period | Change vs no DFT | ibex min period | Change vs no DFT |
| --- | --- | --- | --- | --- |
| No DFT | 0.889 ns | – | 2.147 ns | – |
| Injector only | 0.901 ns | +1.4 % | 2.161 ns | +0.6 % |
| Injector + XOR tap (proposed) | 0.933 ns | +5.0 % | 2.196 ns | +2.3 % |
| MUX + XOR tap (papers 11/13) | 1.372 ns | +54.3 % | 2.974 ns | +38.5 % |

Repair recovers part of every scheme's cost, but the series MUX still costs about half of aes's clock period. The
proposed scheme ends at 5 % on aes and 2.3 % on ibex, and its injector here is a conservative 1.7 fF stand-in. With
ATPG-guided observation (`../night_results.md`) about half of the XOR taps go away, which should cut the tap share
of that cost roughly in half.
