# Getting started: pre-bond testability for high-density hybrid bonding

Source: the problem statement (one slide; not included in this repo).

## 1. Problem in one paragraph

Hybrid bonding (HB) lets one combinational logic cluster be split across two dies at gate level.
Before stacking, each wafer needs a chip-probing (CP) test so only good dies get bonded.
Pre-bond, every cross-die signal is a dangling wire: an input from the absent die is uncontrollable,
and an output to the absent die is unobservable. HB pads are too small to probe, timing margin on
cross-die paths is too small for a wrapper chain, and there are hundreds of thousands of such
signals. Target: a hardware + software test scheme reaching **≥97 % ATPG coverage on a
5 M-gate design with 500 k cross-die signals**, at acceptable cost. Validate first on
Open3DBench or ITC99 netlists split by an open partitioner or at random, then on real data.

Current industry fallbacks, both rejected by the problem owner:
- Skip pre-bond test and do post-bond only. This loses yield and cost, since one bad die kills the stack.
- Reduce cross-die signals and add a few test pads. Coverage stays low.

## 2. Core bottleneck

**Density ratio.** 500 k cut signals for 5 M gates is one cut per ten gates. Average logic depth
between scan cells is often 10–30 gates, so nearly every logic cone touches a cut. Pre-bond
untestability is therefore not a boundary effect; it covers almost the whole die.
The experiment in section 5 shows coverage near 2–11 % with no DFT.

**Classic fix does not fit.** The textbook answer is an IEEE 1500 / 1838 style die wrapper:
one wrapper cell per cut signal. At 500 k cells this costs:
- Area. Half a million extra scan flops. At roughly 6–8 gate equivalents per scan flop, that is
  3–4 M gate equivalents, comparable in size to the 5 M-gate design itself. Counting both dies'
  sides of each signal doubles it.
- Timing. Each input-side wrapper cell puts a MUX, and often a flop, in series on a path whose
  whole point was to be as short as an on-die wire. HB was chosen to remove that delay.
- Test data. More scan cells means longer chains or more chains behind very few probe pads.

**Asymmetry between observe and control.**
- Observation is cheap in timing. A cut output can be tapped and fed into an XOR space
  compactor or an observation scan cell. This adds load on the net, not a series gate.
- Control is expensive in timing. Forcing a value onto a cut input needs a MUX or similar in series,
  or a tri-state / pass-gate driver on the net that is off after bonding. The second option adds
  load only, but carries contention and leakage risk.
- Coverage needs both. Section 5 shows observation alone or control alone each recovers only part
  of the loss.

**So the real optimization problem is:** choose, for each cut signal, one of
{dedicated wrapper cell, shared control, compacted observation, reuse of an existing scan cell, nothing}
to reach 97 % coverage with minimal added cells, zero timing violations on critical cross-die paths,
and a scan-data volume that fits through a handful of CP pads.
It resembles test point insertion (TPI) plus wrapper-cell minimization, under timing constraints and at
a scale of 10^5–10^6 decision variables.

Secondary bottlenecks to keep in mind:
- **Access.** HB pads cannot be probed, so all scan data enters through a few dedicated CP pads.
  Strong on-die compression (EDT-like decompressor/compactor or a streaming scan network) is mandatory.
- **Clock and power pre-bond.** With gate-level splitting, a die may lack a complete clock tree or
  power grid on its own. Each die needs a self-contained test clock and PDN for CP.
- **ATPG scale.** Open-source ATPG does not scale to 5 M gates. Use open tools for method research on
  ITC99 / Open3DBench; final numbers on the 5 M-gate case need a commercial engine.
- **Partition co-design.** The partition is an input in the problem statement, but DFT-aware
  partitioning, cutting at flop boundaries where possible, is a legitimate lever to propose.

## 3. Reading order

Local open-access copies are in `prebond-papers/`. Others need IEEE Xplore access.

1. **Vocabulary and standard architecture.** Siemens blog (`siemens-3d-dft.html`), then Marinissen et al.,
   *3D DfT architecture for pre-bond and post-bond testing*, 3DIC 2010 (`prebond-papers/01-…`), and the
   standardizable die wrapper paper (`open3dbench-references/papers/76-…`). Learn wrapper, PTAP/STAP, FPP, KGD.
2. **The exact problem, circuit-partitioned 3D.** Lewis and Lee, *Testing circuit-partitioned 3D IC designs*,
   ISVLSI 2009 (slides `02-…`), their ITC 2007 scan-island paper, and *Designing 3D test wrappers for
   pre-bond and post-bond test*, ICCD 2011 (`03-…`). This is your closest prior art.
3. **Wrapper-cell minimization by scan-cell reuse.** This is the main baseline to beat.
   - Li and Xiang, *DfT optimization for pre-bond testing of 3D-SICs containing TSVs*, ICCD 2010.
   - Agrawal and Chakrabarty, *A graph-theoretic approach for minimizing the number of wrapper cells for
     pre-bond testing of 3D-stacked ICs*, ITC 2013. Shows the problem is minimum clique partitioning, so NP-hard,
     and evaluates on ITC99. [IEEE](https://ieeexplore.ieee.org/document/6651895/)
   - Ho, Chen, Wu, Hwang, *Timing aware wrapper cells reduction for pre-bond testing in 3D-ICs*, 2019.
     [IEEE](https://ieeexplore.ieee.org/document/9087994/)
4. **Timing recovery after DFT insertion.** Noia and Chakrabarty, *Post-DfT-insertion retiming for delay
   recovery on inter-die paths in 3D ICs*, VTS 2013 / TCAD. [IEEE](https://ieeexplore.ieee.org/document/6548939)
5. **Access through few probes.** Noia and Chakrabarty, *Scan test of die logic in 3D ICs using TSV probing*
   (`04-…`). Also scan-chain and PDN synthesis for pre-bond test (`05-…`).
6. **Gate-level 3D analog: monolithic 3D (M3D).** M3D splits at gate level too, so its DFT literature is close.
   Survey *Advances in testing and DfT solutions for M3D ICs* (`07-…`), Chakrabarty and Lim JETC 2022
   (`08-…`), and Koneru, Kannan, Chakrabarty, *A design-for-test solution based on dedicated test layers and
   test scheduling for M3D ICs*, TCAD 2019.
7. **Test point insertion and compression.** Your existing note on Tamarapalli and Rajski, VTS 1996
   (`~/d/vts96b.pdf`); Rajski et al., *Embedded deterministic test*, TCAD 2004.
8. **Partitioning context.** *TSV and DFT cost aware circuit partitioning for 3D-SOCs*;
   *Test-TSV estimation during 3D-IC partitioning* (`06-…`); Open3DBench refs 25, 31, 33.

Suggested first week: items 1, 2 and 3. Then reproduce Agrawal and Chakrabarty's reuse result on ITC99 with
the harness below, because it is your baseline.

## 4. Tool setup

### Remote machine `wn` (ready now)

Already present and verified on 2026-11-24:
- `~/git/librelane`, LibreLane 3.0.17.
- `~/git/difetto`, Donn's Difetto: a rewrite of Fault as a LibreLane plugin. It adds scan-chain
  insertion (`DifettoPNR`), Quaigh ATPG (`DifettoATPG`) and cocotb chain/vector simulation (`DifettoTest`).
- FOSSi Nix binary cache configured in `/etc/nix/nix.conf`.
- `~/research/dft`, synced copy of this folder, plus `benchmarks/I99T` and `exp/`.

Enter the environment and run the bundled example:

```bash
ssh wn
cd ~/git/difetto
nix develop
python3 -m librelane ./test/spm/config.yaml --run-tag pnr  --flow DifettoPNR  --overwrite
python3 -m librelane ./test/spm/config.yaml --run-tag atpg --flow DifettoATPG --overwrite \
  --with-initial-state ./test/spm/runs/pnr/*-difetto-cut/state_out.json
# README is stale here: pass the FINAL pnr state, not *-difetto-chain,
# otherwise ValidateChain fails with "missing required input 'logical_nl'".
LAST=$(ls -d test/spm/runs/pnr/[0-9]*-* | sort -t/ -k5 -V | tail -1)
python3 -m librelane ./test/spm/config.yaml --run-tag test --flow DifettoTest --overwrite \
  --with-initial-state ./test/spm/runs/atpg/*-difetto-quaighsim/state_out.json \
  --with-initial-state "$LAST/state_out.json"
```

Result on `spm`: 948 of 952 faults detected, 99.58 %, 19 patterns, chain test passed.

What each tool is for in this project:
- **Quaigh (`quaigh atpg x.bench`)** is the fast loop for method research on ITC99 `.bench` netlists.
- **LibreLane + Difetto** measures the physical cost of a DFT scheme: area, timing on cross-die paths, and
  chain integrity, on sky130 / gf180 / ihp-sg13g2.
- **Open3DBench OpenROAD-3D** (`~/Open3DBench`) gives a real 3D placement with HB terminals on NanGate45_3D.
  Use it later to measure wrapper / test-point timing impact in a 3D context. LibreLane itself is 2D only.

### Local laptop

Not recommended: the disk is 99 % full, with about 7 GB free. A LibreLane Nix shell plus a PDK needs several GB.
If needed, add the FOSSi cache lines to `/etc/nix/nix.conf` and restart the daemon:

```
extra-substituters = https://nix-cache.fossi-foundation.org
extra-trusted-public-keys = nix-cache.fossi-foundation.org:3+K59iFwXqKsL7BNu6Guy0v+uTlwsxYQxjspXzqLYQs=
```

Then `git clone https://github.com/librelane/librelane && cd librelane && nix-shell && librelane --smoke-test`.

## 5. First experiment

Harness: `exp/README.md`. Full table: `exp/results.md`.

On ITC99 b14 and b17 split at 0.13–0.22 cut nets per gate:
- No DFT gives 5–18 % pre-bond coverage.
- 8:1 shared control plus 8:1 XOR observation gives 97.7–99.6 % relative to a full wrapper,
  with 8x fewer test cells.

The likely research contribution is a timing-safe control mechanism plus a smart grouping algorithm
that keeps this coverage at 5 M gates.
