# Pre-bond DFT literature: what the papers say, what to learn, what to do next

Scope: the 18 papers in `prebond-papers/`, read against the target problem.
That problem asks for at least 97 % pre-bond ATPG coverage on 5 M gates with 500 k hybrid-bond (HB)
cross-die signals. HB pads cannot be probed, and cross-die paths cannot afford a wrapper chain.

Note on terms. Most papers say TSV (through-silicon via). For this problem, read every "TSV" as
"HB cross-die signal". "Inbound" means a signal arriving from the other die; pre-bond it needs control.
"Outbound" means a signal leaving to the other die; pre-bond it needs observation.

## 1. The literature in four families

| Family | Papers | Core idea |
| --- | --- | --- |
| A. Standard die wrapper and access | 01, 10, 16, ref 76 in `open3dbench-references` | A wrapper cell on every die boundary signal, plus dedicated probe pads and a test access mechanism |
| B. Circuit-partitioned pre-bond test | 02, 12, 03 | Treat each die as a "scan island"; border scan cells make partial logic testable |
| C. Wrapper-cell minimization | 13, 11, 14, 18 | Reuse existing scan cells for boundary signals; optimize which ones; or partition to make reuse easier |
| D. Cost of DFT: timing, access, power, compression | 15, 04, 05, 06, 17, 07, 08, 09 | Recover delay, deliver scan data and power through few probes, compress patterns |

## 2. Paper by paper

Relevance is to the target problem. High means read closely.

### Family A: standard architecture

**01. Marinissen et al., 3D DfT architecture for pre-bond and post-bond testing, 3DIC 2010. Relevance: medium, read first for vocabulary.**
- Proposes a die-level wrapper based on IEEE 1500 or 1149.1. It has serial and parallel test access, "TestElevators" that carry test data up and down the stack, and "TestTurns" that loop it back.
- Every non-bottom die gets extra probe pads for pre-bond test. Wrapper boundary cells sit on every inter-die signal.
- Claims negligible cost for medium and large SoCs. That holds when inter-die signals number in the thousands, not 500 k.
- Learn: the test modes (InTest, ExTest, pre-bond, post-bond) and why each die must be testable on its own.
  This architecture later became IEEE 1838.

**10. Marinissen, Testing TSV-based 3D stacked ICs, DATE 2010. Relevance: low-medium.**
- Overview of the 3D test flow: many possible pre-bond and post-bond wafer tests, each to be justified economically.
- States that probing TSV tips and landing pads is very hard. HB is harder still.
- Learn: the test-flow economics argument. It is the reason the problem statement rejects "post-bond only".

**16. Koneru, Kannan, Chakrabarty, Dedicated test layers for monolithic 3D, TCAD 2019. Relevance: medium.**
- Monolithic 3D (M3D) has gate-level vertical vias, like fine-grained HB.
- Proposes a dedicated test layer between functional layers. It gives control and observation of interface
  signals, probe pads on all but the top layer, and serial plus parallel interfaces.
- Builds a cost model showing this beats an IEEE P1838-style wrapper over a wide range of via densities.
- Adds wafer-level test scheduling under power and probe-pad limits.
- Learn: at very high via density, people stop putting cells per signal and restructure the test hardware.
  Also learn the cost-model method, since you must argue "acceptable cost".

### Family B: circuit-partitioned pre-bond test

**12. Lewis and Lee, A scan-island based design enabling pre-bond testability in die-stacked microprocessors, ITC 2007. Relevance: high.**
- Each die layer becomes a "scan island", borrowed from the Alpha 21364's test islands.
  Layer border scan flops isolate it, and a layer test controller links its chains to the chip's 1149.1 TAP.
- Two cases for border signals. If a layer input directly drives a register, or a register directly drives
  a layer output, the existing register is reused. Otherwise a new border scan flop is added.
- Emphasizes reuse post-bond, because hardware used only pre-bond is wasted area.
- Result on an Alpha 21264-based 3D floorplan: 2397 inter-die signals, 0.2 % area overhead.
  The split is architecture-level, by functional block, so signals are few.
- Learn: the island abstraction, and the first reuse rule of "if a flop is already at the boundary, use it".

**02. Lewis and Lee, Testing circuit-partitioned 3D IC designs, ISVLSI 2009, slides. Relevance: high.**
- Extends scan islands to circuit-level splits, the finest granularity, where single circuits such as
  adders span layers.
- Example: a bit-split Kogge-Stone adder with even bits on one layer and odd bits on the other.
  TSVs shuffle propagate and generate signals at the first logic level.
- Conclusion: even circuit-partitioned designs can mostly be scan-tested, but some designs need new
  test algorithms. Full 3D test can cost about the same as planar test.
- Also motivates pre-bond test with stack yield: 90 % per die gives 81 % for 2 layers and 44 % for 8.
- Learn: this is the closest framing of your problem. Their "some designs need new methods" is exactly
  the regime the target problem is in.

**03. Lewis, Panth, Zhao, Lim, Lee, Designing 3D test wrappers for pre-bond and post-bond test of 3D embedded cores, ICCD 2011. Relevance: low-medium.**
- Wrapper chain design for 3D IP cores using Best Fit Decreasing and Kernighan-Lin partitioning.
- Optimizes test time and reuses 93 % of the pre-bond wrapper wiring for post-bond, at 0.06 % above minimum test time.
- Learn: wrapper-chain balancing and reuse across test modes. Useful later for chain design, not for the core problem.

### Family C: wrapper-cell minimization by reuse (your baseline)

**13. Li and Xiang, DfT optimization for pre-bond testing of 3D-SICs containing TSVs, ICCD 2010. Relevance: high. The first reuse method.**
- Key observation: each cross-die signal has a direction. The sending end needs only observation and the
  receiving end only control, so one cell per end, not two.
- Control: an existing primary or pseudo-primary input (a scan flop output) drives the inbound end through a MUX.
  Rule: the flop's fan-out cone must not overlap the signal's fan-out cone. Otherwise the shared value
  blocks some gates, which lowers coverage.
- Observation: the outbound end is XORed into the D input of an existing scan flop, gated by a MUX.
  Rule: their fan-in cones must not overlap, to avoid aliasing.
- New cells are added only when no compatible flop exists, and new cells are kept off the functional path.
- Greedy ordering by a conflict matrix: the hardest signals go first, and the least reusable flops are spent first.
- Results on ITC99 b17 to b22, hMetis-style 2-die splits:
  - 99.3 % of cross-die signals made testable by reuse.
  - 65.7 % fewer added flip-flops than two wrapper cells per signal.
  - 20.1 % less area and about 63 % less test data volume.
  - Only a small coverage loss.
- Learn: the control/observe split and the cone-overlap compatibility rule. Every later paper uses them.

**11. Agrawal and Chakrabarty, A graph-theoretic approach for minimizing the number of wrapper cells, ITC 2013. Relevance: high. The formal baseline.**
- Motivating data from a commercial ATPG run on OpenCore designs split into 2 or 4 dies:
  - Without wrappers, die coverage falls to 20–87 % stuck-at and 8–81 % transition.
  - With wrappers it is 99–100 % stuck-at and 94–98 % transition.
- Proves wrapper-cell-count minimization is equivalent to minimum clique partitioning, so NP-hard.
  - Nodes are flops and cross-die signals.
  - Edges join compatible pairs whose cones do not overlap.
  - Each clique shares one cell.
- An added wrapper cell can serve several signals.
- Uses graph-coloring heuristics, called OCAT and MCAT, plus an exact ILP for small circuits. MCAT matched the ILP optimum on b01–b06.
- Timing handled crudely:
  - Drop flops on critical paths from the candidates.
  - Cap how many flops may be reused.
  - Cap how many signals one flop may serve, to limit capacitive load.
  - Drop flop-signal pairs that are far apart in the layout.
- Coverage and pattern count stay essentially equal to the full-wrapper case.
- Caveat: the benchmarks have about 0.025–0.05 cross-die signals per gate. For example, b20 has 508 signals
  for about 19.7 k gates.
- Learn: the problem formulation as graph coloring, and the knobs p and q. Reproduce this; it is the number to beat.

**14. Ho, Chen, Wu, Hwang, Timing aware wrapper cells reduction for pre-bond testing in 3D-ICs, 2019. Relevance: medium-high.**
- Builds on 11. Adds an accurate timing model of reuse using capacitive load and wire delay, and reports
  no timing violations.
- Relaxes the no-overlap rule: overlapping cones are allowed if a commercial ATPG confirms no coverage loss.
  That enlarges the solution space by about 1–6 % edges.
- Gain: 0.9–6 % fewer wrapper cells than 11. Stuck-at coverage is about 99.5–99.7 % and transition about 99 % on b20–b22 with 4 dies.
- Learn: the no-overlap rule is conservative, and checking with ATPG in the loop helps. Gains are small at these densities.

**18. Kumar, Reddy, Pomeranz, Becker, TSV and DFT cost aware circuit partitioning for 3D-SOCs. Relevance: medium.**
- Changes the partitioner instead of the DFT. "Ordered Block Partitioning" uses a hypergraph with
  dynamically weighted edges to cut fewer signals and need fewer added scan cells.
- About 15 % fewer TSVs than prior partitioning, with much fewer extra pre-bond scan cells.
- Learn: partitioning is a DFT lever. The problem fixes the partition, but you can propose a DFT-aware one as a co-design option.

### Family D: cost of DFT

**15. Noia and Chakrabarty, Post-DfT-insertion retiming for delay recovery on inter-die paths, VTS 2013. Relevance: high for the timing side.**
- Wrappers made of gated scan flops add two clocked stages on each cross-die path. They add a bypass mode so
  functional mode skips the extra clocking.
- Then retiming moves registers so on-die slack absorbs the added DfT delay. Done at die level and at stack level.
- On a DES design split into 2 to 4 dies, retiming recovered 100 % of the added delay in most cases.
  Pattern count barely changed. Area overhead grows with the number of dies.
- Learn: you need not avoid all delay if you can retime. The limit is that it needs slack somewhere along the
  path, and fine-grained HB designs are tuned to have little.

**04. Noia, Panth, Chakrabarty, Lim, Scan test of die logic in 3D ICs using TSV probing. Relevance: low-medium.**
- Uses a probe card that shorts groups of TSV tips into networks to shift scan data pre-bond without oversized pads.
- The best configuration depends on the ratio of probe needles to scan chains. Shift clocks stay near packaged-test speeds.
  Area is 1.0–2.2 %.
- Learn: pre-bond scan is bandwidth-limited by probe access. Contacting HB pads directly is ruled out, so
  your access is a few dedicated pads, which strengthens the case for compression.

**05. Panth and Lim, Scan chain and power delivery network synthesis for pre-bond test, VTS 2011. Relevance: medium.**
- 3D scan chains get cut into fragments pre-bond. Each die needs its own scan I/O and power probe pads.
- Studies scan-TSV count against wirelength and power, and power-pad placement against IR drop during pre-bond test.
- Learn: each die must have stand-alone power and scan access. With gate-level HB splits, check this early.

**06. Panth, Samadi, Lim, Test-TSV estimation during 3D-IC partitioning. Relevance: low.**
- Quick estimate of the Pareto-optimal number of extra TSVs that test access needs for a partition.
  Multi-die test time is dominated by the bottom die.
- Learn: test access is a resource to budget during partitioning.

**17. Rajski et al., Embedded deterministic test (EDT), TCAD 2004. Relevance: high for access.**
- An on-chip linear decompressor feeds many short internal scan chains from a few tester channels. A
  compactor merges the outputs, with X-masking.
- Achieves 10x compression routinely and up to 100x, with standard ATPG flow and any fault model.
  Example: 500 k gates, 31 k scan cells, 5 channels, 65 chains, 11x compression.
- Does not touch functional paths.
- Learn: this is how scan data for a 2.5 M-gate die gets through a handful of CP pads. It is also the
  same linear-algebra idea that could drive many cross-die control points from few sources.

**07. Banerjee, Chaudhuri, Hung, Chakrabarty, Advances in testing and DfT for M3D, DATE 2021. Relevance: medium.**
- M3D-specific DfT:
  - BIST for inter-layer vias using only two patterns, with minimal fault masking.
  - Tier-level fault localization using observation points.
  - Delay testing under process variation and power-supply droop.
- Learn: observation points are the cheap, accepted tool for gate-level 3D. Delay faults on vertical links matter.

**08. Chakrabarty, Lim et al., Design automation and test solutions for monolithic 3D ICs, ACM JETC 2022. Relevance: background.**
- Survey of M3D EDA: tier partitioning, placement, clock trees, thermal, DfT and delay test.
- Relevant detail: a pre-bond testable 3D clock tree completes each die's tree with redundant routing,
  plus a TSV buffer and a transmission gate that are only active in test mode.
- Learn: a test-only transmission gate on a cross-die net is an established trick for clocks. The same
  idea could control signal nets without a series MUX.

**09. Fault, an open source DFT toolchain, WOSET 2019. Relevance: tooling.**
- Open-source scan insertion and chain stitching, plus pseudo-random and PODEM/Atalanta ATPG, on Yosys
  netlists. Stuck-at only.
- Learn: its successor Difetto is what is installed on `wn`.

## 3. What to learn from the literature as a whole

1. **The problem is solved in principle but at 2–5x lower density.** Every reuse paper evaluates hMetis or
   performance-driven splits with roughly 0.02–0.05 cross-die signals per gate. The target case is 0.1, from a
   gate-level split. Compatible reuse partners get scarcer as density rises, because cones overlap more.
2. **Everyone uses the same two primitives.** For control, a MUX on the receiving gate driven by a compatible scan
   flop. For observation, an XOR into a compatible scan flop's D input. The compatibility test is
   "fan-out cones disjoint" for control and "fan-in cones disjoint" for observation.
3. **The MUX on the control side is the unsolved part.** Papers 11 and 14 only limit the extra load on reused
   flops. None removes the series MUX from the cross-die path. Paper 15 recovers delay by retiming, which needs slack.
   That is exactly the "small timing margin" the problem statement names.
4. **The compatibility rule is conservative.** Paper 14 gained by allowing overlap and checking with ATPG.
   In this project's own ITC99 sweep (`exp/results.md`), random 8:1 control sharing with no overlap check lost
   only 0–2 coverage points. Smarter sharing, checked by ATPG, has a lot of room.
5. **Formal framing exists and scales badly.** Clique partitioning or graph coloring on 500 k signals plus
   millions of flops has a quadratic compatibility graph. You need cone signatures such as bitsets or MinHash, or
   locality from the layout, to build it.
6. **Access and compression are separate, solved problems.** EDT-style compression plus a few dedicated pads
   handles scan data. Plan for it, but do not make it the research contribution.
7. **Fault models.** Stuck-at near 99 % is easy once boundaries are handled. Transition coverage is 2–5
   points lower in papers 11 and 14. HB signals are short and timing-critical, so expect the problem owner to care about
   transition faults too.
8. **Partitioning is a lever.** Papers 12 and 18 show that cutting at register boundaries, or biasing the
   partition, removes most of the DFT cost. Propose it as an option, even if the baseline partition is fixed.

## 4. Gap between prior art and the target

| Aspect | Prior art assumes | Target problem |
| --- | --- | --- |
| Cross-die signals per gate | 0.02–0.05, min-cut splits | about 0.1, gate-level splits |
| Scale | 10^3–10^4 signals, up to 200 k gates | 5 × 10^5 signals, 5 M gates |
| Timing of control point | MUX in series, limited by load caps or fixed by retiming | Margin too small for a series element |
| Pre-bond access | Probe pads or TSV probing | HB pads not probeable; few test pads |
| Evaluation | Commercial ATPG, stuck-at plus transition | 97 % ATPG coverage, cost "acceptable" |

## 5. What to do next

### Week 1: read and reproduce the baseline
1. Read in this order: 12, 02, 13, 11, 14, then 15 and 17. Skim 01 and 16 for vocabulary and the cost model.
2. Add a `reuse` mode to `exp/prebond_exp.py`. For each cross-die signal, assign a compatible existing scan
   flop under the disjoint-cone rule, greedily as in paper 13. Count added cells and measure coverage.
3. Run it on b20, b21 and b22 with an hMetis-like low-cut split, to match papers 11 and 13 numbers.
   Then run it at 0.1 signals per gate.
   - Hypothesis to test: at HB density the fraction of signals with a compatible partner collapses.
   - Why it matters: it would show why the current industrial approach plateaus.

### Week 2: fix the evaluation so numbers are trustworthy
4. Model floating inputs as X, not as constants. Quaigh has no X input. Options are a small three-valued
   fault simulator in Python on the `.bench` netlist, or Fault/Atalanta. Count only faults on original gates.
5. Use a real partitioner. Install KaHyPar or hMetis on `wn` and produce splits with controlled cut density.
   Better still, take Open3DBench's die assignment of a real design.

### Weeks 3–4: attack the real bottleneck, timing of control
6. Compare three control primitives in LibreLane/Difetto on sky130, using static timing analysis on the cross-die path:
   - (a) a MUX in series, as in papers 11 and 13;
   - (b) a test-only tri-state or transmission-gate driver on the receiving HB net, as in the clock-tree trick from paper 08;
   - (c) gated scan flop with bypass plus retiming, as in paper 15.

   Measure added delay, load and area per signal.
7. Design sharing for primitive (b): one test source drives many cross-die inputs. Group them by
   structural independence, or by an EDT-like linear network, so ATPG keeps coverage. Check groups with ATPG in the loop.

### Weeks 5–6: scale and package
8. Make compatibility scale. Compute cone signatures once, then use locality-sensitive grouping and layout
   proximity instead of an all-pairs graph. Target b19 (225 k gates) first, then the largest Open3DBench design.
9. Add transition-fault coverage. Quaigh offers only random multi-cycle sequential patterns, not a
   transition-fault model, so plan on launch-on-capture simulation of your own or a commercial tool.
   The 5 M-gate check on real data would use commercial ATPG.
10. Write the cost model: added cells, area, delay on cross-die paths, test data volume and CP pad count.
    Follow paper 16's method. This answers the problem's "acceptable cost" requirement.

### Expected contribution
A pre-bond scheme for HB with:
- (1) a control mechanism that adds load but no series delay on cross-die paths;
- (2) aggressive, ATPG-verified sharing of control and XOR-compacted observation;
- (3) a scalable grouping algorithm.

Validated first on ITC99 and Open3DBench at 0.1 signals per gate, then evaluated on real industrial data.
