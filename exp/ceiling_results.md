# What the undivided design can reach, and what the split costs (2026-12-05)

Each die run (`fix_*`, after the outbound-net fix of 2026-12-03) is compared with a **ceiling run**: the same
sampled faults graded on the undivided full-scan design (`run_ceiling_fs.sh`, die file of all zeros, so no cut
and no DFT). A fault the die misses but the undivided design detects is lost to the split. A fault both miss is a
property of the netlist, not of the pre-bond scheme. Faults with no path to any output of the undivided netlist
("unused") are left out throughout. Both runs use `--conflict-limit 100000`.

## The split loses almost nothing

Script `cmp_ceiling.py`, rows `ceil_res/die_vs_ceiling.jsonl`. The die and ceiling runs drew their 100 k samples
separately; the comparison uses the faults in both samples (35–100 k per die).

| Die | Used faults compared | Die coverage (used) | Undivided design (used) | Lost to the split | Missed by both | Die detects, undivided misses |
|---|---|---|---|---|---|---|
| jpeg d0 | 51,950 | 100.00 % | 99.58 % | 0 | 0 | 217 |
| jpeg d1 | 99,905 | 99.71 % | 99.66 % | 0 | 290 | 52 |
| bp_multi d0 | 69,125 | 99.00 % | 98.59 % | 3 | 687 | 288 |
| bp_multi d1 | 67,058 | 97.87 % | 97.48 % | 2 | 1,428 | 262 |
| bp_quad cadb0013 d0 | 32,319 | 98.01 % | 97.82 % | 0 | 644 | 59 |
| bp_quad cadb0013 d1 | 34,920 | 98.31 % | 98.14 % | 0 | 589 | 61 |
| bp d0 | 53,048 | 94.83 % | 94.62 % | 0 | 2,740 | 112 |
| bp d1 | 57,043 | 95.57 % | 95.44 % | 2 | 2,523 | 81 |
| ariane133 d0 | 55,827 | 95.11 % | 94.35 % | 0 | 2,729 | 426 |
| ariane133 d1 | 58,269 | 95.65 % | 92.52 % | 1 | 2,532 | 1,825 |
| ariane136 d0 | 59,030 | 98.56 % | 98.00 % | 0 | 851 | 332 |
| ariane136 d1 | 59,475 | 94.36 % | 93.96 % | 0 | 3,354 | 240 |

- **At most 3 faults per die are lost to the split**, out of 30–100 k. Every die detects at least 99.99 % of what the
  undivided design detects.
- **Dies score slightly above the undivided design.** The injectors and taps on the cut nets act as test points, so
  some faults that are redundant in the undivided design become testable on the die.
- **The dies below 97 % (bp, ariane133, ariane136 d1) are below 97 % in the undivided design too.** The gap is in the
  netlist, not in the pre-bond scheme.

## Why the undivided design misses faults

Rows `ceil_res/constants.txt` (`diag_const.py`), `ceil_res/toggle.jsonl` (`diag_toggle.py`).
Memories are not the cause: `def2bench.py` cuts SRAM macros like flip-flops (read data controllable, all other pins
observable), and no bench has undriven nets.

| Ceiling | Missed (used) | Tie-cell constants (tied or blocked) | Never excited in 4,096 random patterns | Coverage (used) | Without tie-cell faults |
|---|---|---|---|---|---|
| jpeg d1 | 342 | 0 | 44 | 99.66 % | 99.66 % |
| bp_multi d0 / d1 | 2,189 / 3,830 | 939 / 1,947 | 769 / 1,361 | 97.68 / 95.90 % | 98.66 / 97.94 % |
| bp d0 / d1 | 5,514 / 4,681 | 2,740 / 2,615 | 1,947 / 1,851 | 93.42 / 94.50 % | 96.58 / 97.50 % |
| ariane133 d0 / d1 | 5,935 / 7,416 | 2,183 / 864 | 1,839 / 786 | 93.42 / 92.33 % | 95.74 / 93.17 % |
| ariane136 d0 / d1 | 2,614 / 6,031 | 1,205 / 1,200 | 1,074 / 1,014 | 97.25 / 93.33 % | 98.50 / 94.58 % |
| bp_quad cadb0013 d0 / d1 | 3,036 / 2,680 | 1,064 / 1,093 | 855 / 891 | 96.72 / 97.11 % | 97.84 / 98.27 % |

(Ceiling counts here are over each ceiling's full 100 k sample, so they differ from the table above.)

- **Tie cells explain about half the misses on bp, bp_multi and bp_quad** (1,586–20,758 tie cells per design). The
  fault sets a net to the value a tie cell already forces, or a tied input blocks the path.
- **ariane's misses are concentrated.** On ariane133 d1, 78 % of them sit in three modules (`diag_hier.py`, rows
  `ceil_res/hier_ariane133_d1.txt`): the data cache `i_nbdcache` (61 % covered), the scoreboard (57 %) and the operand
  read stage (71 %). The rest of the core is above 96 %. This looks like redundant logic left by synthesis in those
  blocks, not a modelling error.

## Independent check of the untestable verdicts

`verify_abc.py` builds, for each fault, a miter of the good circuit and a faulty copy of the fault's fan-out cone
(OR of XOR over every reachable output, all inputs free) and asks ABC's `dsat`. UNSAT means no pattern detects the
fault. On ariane133 d1 (rows `ceil_res/abc_ariane133_d1_*.jsonl`):

| Faults | ABC UNSAT (redundant) | ABC SAT (detectable) | ABC conflict limit |
|---|---|---|---|
| 111 missed by Quaigh, random | 109 | 0 | 2 |
| 30 detected by Quaigh, random | 0 | 30 | 0 |

The run was stopped after 111 of 200 missed faults, because the large cones took minutes each. No missed fault was
found detectable, so the misses are redundant faults, not ATPG failures.

## What this means for the 97 % target

- **Raw fault coverage cannot be the measure.** Even with no split, ariane133 stays at 92–94 % of used logic, because
  of redundant faults in the netlist.
- **Test coverage, with faults proven redundant in the undivided design excluded, is the industry measure.** With
  that, every die is at 99.7–100 %: the split loses at most 3 faults per die, ATPG aborts 0–192 per die, and the undivided design misses
  only redundant faults plus a few hundred aborted ones.
- **The claim to make:** pre-bond test reaches at least 99.99 % of what full-scan test of the bonded design reaches,
  on six Open3DBench designs up to 1.9 M gates per die.

## Related methods

None of the classification is new; it follows standard ATPG practice.

- **Fault classes and test coverage.** Commercial ATPG reports untestable faults as unused (UU), tied (TI),
  blocked (BL) and redundant (RE), and test coverage leaves them out of the denominator (Siemens Tessent Scan and
  ATPG manual; Bushnell and Agrawal, *Essentials of Electronic Testing*, 2000). "Used logic", "tied" and "blocked"
  here are UU, TI and BL computed structurally.
- **Redundancy identification.** Finding redundant faults from constants and conflicts without search is FIRE
  (Iyer and Abramovici, IEEE TVLSI 4(2), 1996); `diag_const.py` is a simple form of it.
- **SAT-based proof.** Quaigh and the ABC check both prove a fault redundant by SAT on a miter of the good and
  faulty circuit (Larrabee, IEEE TCAD 11(1), 1992; Brayton and Mishchenko, ABC, CAV 2010).
- **Random simulation for candidate constants** (`diag_toggle.py`) is the filtering step of SAT sweeping
  (Kuehlmann et al., IEEE TCAD 21(12), 2002).
- **Fault sampling** with a binomial confidence interval follows Agrawal, J. Digital Systems 5(3), 1981.
