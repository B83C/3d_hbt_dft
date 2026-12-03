# Catching up: the whole project in order

**Correction, 2026-12-03:** coverage on real layouts and on ITC99 splits left out outbound nets driven by die inputs
(flip-flop outputs and chip inputs), so it is too low and signal counts too small. Reruns are in progress; see the note
at the top of `exp/bpquad_results.md`.

Read this top to bottom. Each chapter names the file to open, the result that matters, and any later correction.
Allow about two hours for everything, or 20 minutes for chapters 1, 2 and 12.

To see the main steps and mistakes run on tiny circuits, start with `exp/demo/run.sh` (`exp/demo/README.md`).

## 1. The problem (`getting-started.md`, sections 1–2)

The problem statement: pre-bond test for hybrid-bonded dies split at gate level. Target: at least 97 % ATPG coverage on
5 M gates with 500 k cross-die signals, about 0.1 per gate, at acceptable cost. Hybrid-bond pads cannot be probed, and
cross-die paths cannot afford a wrapper chain.

Pre-bond, an inbound cross-die signal is floating, so it needs control. An outbound one goes nowhere, so it needs
observation. Section 2 explains why the textbook die wrapper fails at this density.

## 2. The literature (`paper-summaries.md`)

18 papers in four families. The two that matter most are paper 13 (Li and Xiang) and paper 11 (Agrawal and
Chakrabarty). They reuse existing scan cells for control, through a MUX, and for observation, through an XOR, when the
logic cones do not overlap. Section 4 lists how prior work differs from this problem; read it.

Correction: section 3 calls the area problem secondary. Chapter 7 shows it is not.

## 3. First experiment: how bad is it without DFT? (`exp/results.md`)

ITC99 netlists split into two dies, graded with Quaigh ATPG. With no DFT, coverage falls to single digits, and sharing
test cells looked cheap. Correction: this experiment tied floating inputs to constants, which is optimistic. Chapter 8
redoes it honestly.

## 4. Reproducing the papers (`exp/reuse_results.md`)

Paper 13's one-to-one reuse and paper 11's sharing, swept from the papers' density (about 0.02 nets per gate) to
the problem's (about 0.1). Result: coverage holds within about 0.2 points of a full wrapper everywhere. One-to-one reuse
runs out of scan cells at high density; sharing up to 4 signals per cell does not. So coverage and cell count are
solvable with 2013 methods. The open problem is the MUX they put in series on every inbound path.

## 5. Timing: the series MUX is the bottleneck (`exp/timing/README.md`, first three sections)

Proposed instead: a test-only injector, a tri-state or pass gate that sits on the bond net, is disabled after
bonding, and adds only load.
- **One path, sky130:** a MUX adds about 270 ps; a tri-state injector adds 4–9 ps.
- **Chip level, b20:** critical paths cross the bond 9–24 times, so small per-crossing costs add up.
- **Placed and repaired, b17, b20, b22, typical and slow corners:** at hybrid-bond density the papers' MUX + XOR costs
  39–44 % of the clock period; the injector + tap costs 2–4 %.

## 6. Circuit check of the injector (`exp/spice/README.md`)

ngspice with sky130 models. A disabled injector adds 1–4 ps to a 170–250 ps path; a series MUX adds 114–185 ps. Leakage
is 3–16 pA. A 2-transistor pass gate is the best injector. Two design rules follow: test-enable needs a post-bond
lock-out, and every inbound net must be driven during pre-bond test, since floating receivers draw about 4 µA each.

## 7. Area: the honest count (`exp/timing/area_study.md`, `exp/timing/area_table.md`)

Correction to chapter 5's area figures: they left out the XOR compaction leaf behind each observation tap. Counting
every cell, any per-signal scheme costs a lot of area at 0.1 signals per gate: the papers' scheme about 53 % of logic at
the target, the pass-gate scheme about 23–28 %. The injector is now small; observation is most of the remaining area.

## 8. Honest coverage grading (`exp/partial_results.md`)

`exp/fsim.py` is a three-valued fault simulator: floating inputs stay unknown (X), and only faults on original gates
count. It agrees with Quaigh within 0.2 points. Results:
- Full instrumentation: 99.8–99.97 %.
- Every inbound signal must be controlled; one uncontrolled input poisons its whole cone with X.
- Observation can be pruned; 75 % of outbound signals in largest-cone order still met 97 % on ITC99.

## 9. Transition faults (`exp/tf_results.md`)

Launch-on-capture grading. Pre-bond dies lose 10–27 points of transition coverage against the undivided design with
the same patterns. Absolute numbers are low everywhere because no open tool here generates transition-targeted patterns.
This is still open.

## 10. Larger designs and the Quaigh fork (`exp/large_and_xaware_results.md`)

Quaigh ran out of memory on b19. The fork, https://github.com/B83C/quaigh (branch `x-support`), fixes this: sparse detection
storage takes b18 from 13 GB to 0.48 GB with identical patterns. It also adds `--x-inputs` for X-aware ATPG.
- b18 and b19 (up to 225 k gates) reach 98.4–99.75 %.
- X-aware ATPG adds only 0.5–1 point, so the X limit is structural.
- Correction: stock Quaigh discarded the pattern its SAT solver found, so chapters 3–12 can slightly understate
  coverage, and small differences between schemes may move. The fork now fixes this (b14: 21,945–21,956 detected
  depending on the seed, now 21,982 every time). Only the corrected ibex, aes and bp_quad runs use the fix so far.

- Quaigh also skipped some testable faults (two bugs). On ibex and aes this cost at most 0.08 points. The fork now
  fixes both. Chapter 12 and the bp_quad wrapper comparison have been rerun: sharing now misses
  nothing the full wrapper detects. ITC99 chapters 3–10 have not been rerun (`exp/xor_results.md`).

## 11. Real 3D designs (`exp/o3d_results.md`, `exp/timing/README.md` last two sections)

Open3DBench's contest-placed ibex and aes, converted with `exp/def2bench.py`, which keeps every cell on its placed die
and merges each cross-die net across its bond terminal.
- **Coverage:** corrected to 93.6–99.4 % fault coverage, below 97 % on aes die 0 and ibex die 0. Without logic that
  is unused in the full design it is 99.0–99.98 %. Correction: earlier coverage treated a flip-flop's Q and QN as
  independent inputs and is invalid. The 100 % test-coverage and adjusted-coverage figures are withdrawn too.
- **Timing, OpenROAD on the real placements:** after bounded repair, the papers' MUX + XOR costs 38–54 % of the clock
  period and the proposed injector + tap costs 2.3–5 %.

## 12. Overnight improvements (`exp/night_results.md`)

Rerun on 2026-12-02 with the corrected converter and fixed Quaigh, so these numbers replace the original ones.

- **ATPG-guided observation:** within 0.2 points of observing everything with 45–60 % of outbound signals observed, on
  all eight dies. aes die 0 and ibex die 0 are below 97 % even with everything observed. Area and timing savings are
  not measured.
- **Overlap sharing:** loses 5–43 points. The disjoint-cone rule is essential.
- **Disjoint sharing:** q=4 to q=32 differ by at most 0.01 points. Control cells drop 2.1–5.5 times on ITC99 and
  aes, but barely on ibex (0–4 %). Correction: this file used to say 2–6 times everywhere. New control cells reach
  zero by q=16, but new observation cells mostly do not shrink.

## Where it stands

| Target | Status |
| --- | --- |
| At least 97 % coverage | Above 97 % on fully instrumented ITC99 dies. On real placements, two of four dies are below (93.6 % and 97.0 %, rounded); used logic only, all are above 99 %. 5 M gates not yet shown |
| Timing | Proposed scheme 2–5 % on real placements after repair, against 38–54 % for the papers' scheme |
| Area | About 23–28 % of logic at the target before guided observation; guided observation needs 45–60 % of the observation points, area saved not measured |

Recipe: inject on every inbound signal with a pass gate, share control sources under the disjoint-cone rule
(8–16 signals per cell gets most of the reduction, where there is any), and XOR-observe only the ATPG-selected half of outbound signals.

Open items:
- Rerun real-placement timing and the area table with guided observation, to measure the combined recipe.
- A custom compaction leaf, the next area lever.
- Transition-targeted ATPG.
- Test access: scan compression and probe-pad count.
- The final write-up.

## Machines and tools

Experiments ran on `wn` (NixOS, 12 cores) and `g7` (Arch, 8 cores). Both have the Quaigh fork built in
`~/research/dft/tools/quaigh`. Run Quaigh, LibreLane, OpenROAD and Yosys inside the Difetto Nix shell; `exp/timing/wnrun.sh`
and `g7run.sh` wrap it. `git log --oneline` gives the same story commit by commit.
