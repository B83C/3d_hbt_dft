# 3d_hbt_dft: pre-bond testability for high-density hybrid bonding

Research on an industrial EDA problem: a test scheme that reaches at least 97 %
pre-bond ATPG coverage on a 5 M-gate design split across two hybrid-bonded dies,
with 500 k cross-die signals.

## Start here

- **`CATCHUP.md`: the whole project in order, chapter by chapter, with current
  status and open items.**
- `getting-started.md`: the problem, the core bottleneck, reading order and tool
  setup.
- `paper-summaries.md`: what each of the 18 collected papers says, what to
  learn, what to do next.
- `papers.md`: the paper list with links. The PDFs are not in this repo; see
  "Not in the repo" below.

## Experiments (`exp/`)

See `CATCHUP.md` for the order to read them in. Main result files:

| Result file                                            | Topic                                                                                           |
| ------------------------------------------------------ | ----------------------------------------------------------------------------------------------- |
| `exp/results.md`                                       | First pre-bond coverage sweep on ITC99 (constant-tie model, superseded by `partial_results.md`) |
| `exp/reuse_results.md`                                 | Reproduction of papers 11 and 13 across cross-die density                                       |
| `exp/timing/README.md`                                 | Timing: one path, chip level, placed and repaired, and real Open3DBench 3D placements           |
| `exp/spice/README.md`                                  | Circuit-level injector check in ngspice                                                         |
| `exp/timing/area_study.md`, `exp/timing/area_table.md` | Area per signal and scaled to the target                                                        |
| `exp/partial_results.md`                               | Honest three-valued grading; partial instrumentation                                            |
| `exp/tf_results.md`                                    | Transition faults, launch-on-capture                                                            |
| `exp/large_and_xaware_results.md`                      | b18, b19 and X-aware ATPG with the Quaigh fork                                                  |
| `exp/o3d_results.md`                                   | Coverage on real Open3DBench 3D placements                                                      |
| `exp/bpquad_results.md`                                | Preliminary coverage on bp_quad, 1.17 M logic cells                                             |
| `exp/demo/`                                            | Walkthrough you can run: wrong and right results side by side                                   |
| `exp/xor_results.md`                                   | Faults Quaigh wrongly skipped: effect on ibex and aes, and the fix                              |
| `exp/night_results.md`                                 | ATPG-guided observation and sharing limits                                                      |

Headline:

- Stuck-at fault coverage exceeds 97 % on the fully instrumented ITC99 dies
  tried at hybrid-bond density, up to 225 k gates.
- On the real ibex and aes placements it is 93.6-99.4 %, below 97 % on two of
  four dies. Without logic that is unused in the full design it is 99.0-99.98 %.
  Earlier ibex, aes and bp_quad coverage was invalid; see `exp/o3d_results.md`.
- On bp_quad (1.17 M logic cells) it is 89.5-91.3 % on the four dies, and
  96.9-98.3 % for used logic only. Without faults that constants in the design
  also make untestable, it is 98.3-99.3 %. A full wrapper does no better: with
  the fixed Quaigh, sharing misses no fault that a full wrapper detects, on all
  four dies. Preliminary; see `exp/bpquad_results.md`.
- The 5 M-gate target is not yet demonstrated.
- The papers' series-MUX control costs 38–54 % of the clock period on real 3D
  placements after repair.
- A test-only pass-gate injector plus XOR observation costs 2–5 %.
- Area is the remaining cost. A per-die tap budget taps 28 % of outbound nets
  and keeps at least 97.5 % of the undivided design's coverage on all 24 dies.
  That is 1.59 GE per signal with a drawn 4-bit transmission-gate injector
  cell and the dedicated scan cells counted, about 15.9 % of logic at the
  target, above the 10-15 % budget. Matrix (2T read-port) observation brings
  it to 1.24 GE (12.4 %) at the same coverage, or keeps 1.57 GE with every
  rule-1 tap for 99.9-100 % stuck-at coverage. At-speed test adds about
  0.23 GE. See `exp/obs_results.md` (Cost) and `exp/matrix_results.md`.

## Setup

External inputs, cloned next to the repo files:

```bash
git clone --depth 1 https://github.com/cad-polito-it/I99T benchmarks/I99T   # ITC99 netlists
git clone https://github.com/lamda-bbo/Open3DBench Open3DBench               # optional, 3D flow
```

Tools:

- Quaigh ATPG: `cargo install --locked quaigh`, or use the Difetto Nix shell.
- KaHyPar partitioner: `python3 -m venv .venv && .venv/bin/pip install kahypar`.
  The config `exp/cut_kKaHyPar_sea20.ini` comes from the KaHyPar repository.
- LibreLane, Yosys, OpenSTA, OpenROAD:
  `git clone https://github.com/donn/difetto && cd difetto && git checkout b1add98 && nix develop`.
  This needs the FOSSi Nix cache in `/etc/nix/nix.conf`; see
  `getting-started.md`.
- sky130 PDK: fetched by `librelane --smoke-test` into `~/.ciel`. The timing
  scripts hard-code PDK version `0fe599b2afb6708d281543108caf8310912f54af`;
  adjust the path if yours differs.

Run the experiments from `exp/` or `exp/timing/`. They use relative paths such
as `../benchmarks/I99T`.

## Not in the repo

- Paper PDFs, including papers 11 to 18, which were downloaded under a Fudan
  IEEE Xplore licence for personal study. Keep them in `prebond-papers/`
  locally.
- The problem-statement PDF, the Open3DBench paper and the saved Siemens blog
  page.
- `benchmarks/`, `Open3DBench/`, `.venv/` and run directories.

## References cited by the problem statement

1. Niraj K. Jha and Sandeep Gupta, _Testing of Digital Systems_, Cambridge
   University Press, 2003, ISBN 9780521773560.
2. Martin Keim, "Efficient and effective DFT for 3D stacked die", Siemens, 22
   August 2022.
   https://blogs.sw.siemens.com/tessent/2022/08/22/efficient-and-effective-dft-for-3d-stacked-die/
3. Open3DBench, LoL tool and flow: https://github.com/lamda-bbo/Open3DBench.
   Paper: https://arxiv.org/abs/2503.12946.
4. ITC99 benchmarks integrated in IWLS 2005:
   https://iwls.org/iwls2005/benchmarks.html. Mirror used here:
   https://github.com/cad-polito-it/I99T.
