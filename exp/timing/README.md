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
