# Limitations and viability (2026-12-15)

What the results do and do not show. Status: **measured** (we ran it), **estimated** (a model or an assumed number),
**unaddressed** (not studied). Each item says what would close it.

## Cost and whether it pays

1. **Area is above the budget.** Measured (cell counts) and estimated (GE per cell).
   - Stuck-at scheme at the per-die budget (single model, `area_model.py`): 1.59 GE per cross-die signal, 15.9 %
     of logic at 5 M gates / 500 k signals (TG injectors 0.70 + tap XOR leaves 0.66 + dedicated scan cells 0.23).
     With matrix observation (`matrix_results.md`): 1.24 GE, 12.4 % at the same taps and coverage, or 1.57 GE with
     every rule 1 + 2 tap (99.9-100 % stuck-at coverage). At-speed recipe (XOR + scan observation; the matrix is
     static and cannot observe transition faults): about 1.82 GE, 18.2 %. Target 10-15 %. Library-only injector
     (einvn_0): 2.10 GE, 21.0 %.
   - Break-even (`obs_results.md`: (1 + a) Y^(1-a) = 1, cost proportional to area, two dies): pre-bond test pays
     only while die yield is **below 83.9 %** (XOR, 15.9 %), **87.5 %** (matrix, 12.4 %) or **81.4 %** (at-speed,
     18.2 %). Higher overhead lowers the yield at which it pays.
   - Close: the stacked 2-bit TG cell (about 0.42 GE instead of 0.75, undrawn), fewer dedicated cells (they are
     7 GE each; the locality sweep shows how many sharing really saves), testability-aware partitioning
     (stage B: -13.5 % DFT area, placement-blind), a cheaper observation leaf.
2. **The cost model is a mix of libraries.** Netlists are NanGate45 (Open3DBench), areas are sky130 GE, the TG
   cell is drawn in sky130. Ratios at an advanced node (where a scan flip-flop, a XOR and a pass gate scale
   differently, and hybrid-bond pads are about 1 um) are unknown. Estimated. Close: one consistent library,
   ideally the target node.
3. **Dedicated cell cost is assumed.** 7 GE = sky130 `sdfxtp_1`; the launch-capable upgrade (2.5 GE) is an
   estimate, not a drawn cell. Close: draw or pick the cells.
4. **Wafer-to-wafer bonding cannot discard dies.** Unaddressed (argued, not quantified). Pre-bond die test only
   saves cost when good dies can be picked (die-to-wafer). In wafer-to-wafer bonding its value is wafer
   matching (pair wafers by die maps; published heuristics recover a few percent of stack yield) and yield
   learning, which the break-even model above does not cover. Close: ask which bonding flow the target uses;
   if wafer-to-wafer, model matching gain against our area.
5. **Test access is not in the cost.** Unaddressed. 1 um hybrid-bond pads cannot be probed. Pre-bond, scan
   data must reach the die through dedicated probe pads or a few large test pads and scan chains (cited
   prior work), plus test-mode control. Pad count, pad area, test time and pattern volume are not in our
   numbers. Close: a test-access plan and its area and test time.
6. **Power and safety in pre-bond test.** Measured in SPICE, not designed. Every inbound net must be driven
   during pre-bond test (a floating receiver input draws about 4 uA; about 1 A over 250 k nets), and the
   injectors must be locked off post-bond (a wrongly enabled TG leaves the net at about 1.45 V with static
   current). Close: a bond-detect or fuse lock-out, and a pre-bond power budget.

## Coverage claims

7. **ATPG and grading are ours, not a commercial tool's.** Quaigh (our fork) plus our fault simulator; sampled
   faults (100 k stuck-at, 1000 transition sites per die); conflict limits, with aborted faults counted as
   missed. Coverage is reported relative to the undivided design (test coverage), not raw: raw coverage of the
   undivided ariane designs is below 97 % already. Measured, unverified externally. Close: a cross-check of a
   few dies with a commercial ATPG.
8. **Fault models.** Stuck-at and launch-on-capture transition only. No bridging, cell-aware, path delay,
   launch-on-shift, or small-delay faults. At-speed coverage is relative to what launch-on-capture can test in
   the undivided design (65-98 % absolute). Measured for these two models only.
9. **Bond and interconnect defects are not covered.** Unaddressed by design: the wire from the split point to
   the pad and the bond itself go to post-bond interconnect test; a tap covers that wire only at the pad end.
   Repair is out of scope (`tsv-repair.typ`: repair MUXes cost about 23 % of logic at 500 k bonds).
10. **Assumptions behind the rules.** Rule 2 assumes scan-in stitched from the crossing Q net (mux-D cell); it is
    stuck-at only (must be off for at-speed). SRAMs are cut like flip-flops (needs memory bypass or BIST access
    pre-bond). Launch-capable cells are modelled as ideal independent second values (an upper bound).
11. **Unexplained artefacts.** On bp_be d0 the full-wrapper run misses 673 die-input stem faults that the
    structural runs detect (cause not found). Close: debug the full-wrapper netlist path.

## Timing and physical design

12. **Post-bond overhead of the injector is circuit-level only.** Measured in SPICE (TG, extracted junctions):
    +2.1 ps (tt) / +3.3 ps (ss) per crossing, 3-16 pA leakage. Placed-design timing with injectors was measured
    on ibex and aes only (+2-5 %); no full P&R with the 4-bit TG cell, the XOR trees, the dedicated cells and
    their routing. Close: place and route one design with the full recipe.
13. **Sharing ignores wire length** unless the locality sweep's distance limit is used (`run_dsweep_wn1.sh`, in
    progress): shared cells may wire nets from far apart. Close: the sweep, then a routed check.
14. **Partition results are placement-blind.** Stage B (-13.5 % DFT area) uses KaHyPar plus refinement with no
    wire-length or timing term, and assumes we control the split. The placer's own splits optimise timing; ours
    do not. Close: a wire-length proxy, then a placed comparison.

## Scale and generality

15. **Largest die is far below the target.** Largest: bp_quad, about 26 k outbound nets per die, 1.17 M cells;
    the target is 5 M gates and 500 k cross-die signals. The per-signal costs are extrapolated. A tiled scale test
    (bp_quad x 4, about 4.7 M cells, `scale_test/README.md`) runs the stuck-at flow on a 7.5 M-gate die in 30 min and
    12.4 GB, and a densely re-split version with about 507 k cross-die signals (the target count) in 12 min and
    14.4 GB per die. No public 3D design at the target scale exists; both are synthetic (tiled copies). Close: one run at target scale (or a synthetic scale-up).
16. **Designs and splits.** 12 Open3DBench designs, logic-on-logic, NanGate45, their placer's splits. No
    industrial design; no memory-on-logic or three-die stacks.
17. **Novelty is narrower than the full scheme.** Rule 2 is scan reuse (Agrawal 2015, Ho 2019); cone-disjoint
    sharing is from Agrawal/Chakrabarty; rule 3's ranking ties NodeRank (`obs_results.md`, Baselines); weighted
    partitioning toward flip-flop nets is Kumar et al. 2011/2012. Matrix observation (`matrix_results.md`) is
    CrossCheck's grid and readout (Swan et al., ITC 1989). What remains ours: the exact minimal observation set (rule
    1) and its use as a partitioning objective (stage B), the off-path TG injector measured end to end, the at-speed
    recipe for gate-level pre-bond dies, and the node-on-gate read port with rule-1 tap selection for pre-bond use.
