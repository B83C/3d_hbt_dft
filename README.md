# 3d_hbt_dft: pre-bond testability for high-density hybrid bonding

Research on an industrial EDA problem: a test scheme that reaches at least 97 % pre-bond
ATPG coverage on a 5 M-gate design split across two hybrid-bonded dies, with 500 k cross-die signals.

## Start here

- `getting-started.md`: the problem, the core bottleneck, reading order and tool setup.
- `paper-summaries.md`: what each of the 18 collected papers says, what to learn, what to do next.
- `papers.md`: the paper list with links. The PDFs are not in this repo; see "Not in the repo" below.

## Experiments (`exp/`)

| File | What it does | Results |
| --- | --- | --- |
| `prebond_exp.py`, `sweep.sh` | Gate-level two-die split of ITC99, pre-bond coverage under observe/control/sharing options | `results.md` |
| `reuse_exp.py`, `kpart.py`, `sweep_reuse.sh` | Reproduces the scan-cell reuse baselines of papers 11 and 13 across cross-die density | `reuse_results.md`, `reuse_res/` |
| `timing/prim_sta.py` | Delay of each DFT primitive on one bonded path, sky130 OpenSTA | `timing/README.md`, `timing/prim_table.md` |
| `timing/chip_sta.py`, `timing/repair_all.sh` | Chip-level timing and area of each scheme on b20, with OpenROAD repair | `timing/README.md`, `timing/chip_table_*.md` |

Headline so far:
- Coverage is not the bottleneck. Scan-cell reuse keeps coverage within about 0.2 points of a full wrapper.
- Timing is the bottleneck. Series-MUX control costs 15–40 % of the clock period on b20.
- A test-only tri-state injector plus buffer taps costs 3–6 %.
- Area is the next bottleneck.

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
- LibreLane, Yosys, OpenSTA, OpenROAD: `git clone https://github.com/donn/difetto && cd difetto && git checkout b1add98 && nix develop`.
  This needs the FOSSi Nix cache in `/etc/nix/nix.conf`; see `getting-started.md`.
- sky130 PDK: fetched by `librelane --smoke-test` into `~/.ciel`. The timing scripts hard-code PDK version
  `0fe599b2afb6708d281543108caf8310912f54af`; adjust the path if yours differs.

Run the experiments from `exp/` or `exp/timing/`. They use relative paths such as `../benchmarks/I99T`.

## Not in the repo

- Paper PDFs, including papers 11 to 18, which were downloaded under a Fudan IEEE Xplore licence for personal study.
  Keep them in `prebond-papers/` locally.
- The problem-statement PDF, the Open3DBench paper and the saved Siemens blog page.
- `benchmarks/`, `Open3DBench/`, `.venv/` and run directories.

## References cited by the problem statement

1. Niraj K. Jha and Sandeep Gupta, *Testing of Digital Systems*, Cambridge University Press, 2003, ISBN 9780521773560.
2. Martin Keim, "Efficient and effective DFT for 3D stacked die", Siemens, 22 August 2022.
   https://blogs.sw.siemens.com/tessent/2022/08/22/efficient-and-effective-dft-for-3d-stacked-die/
3. Open3DBench, LoL tool and flow: https://github.com/lamda-bbo/Open3DBench. Paper: https://arxiv.org/abs/2503.12946.
4. ITC99 benchmarks integrated in IWLS 2005: https://iwls.org/iwls2005/benchmarks.html. Mirror used here: https://github.com/cad-polito-it/I99T.
