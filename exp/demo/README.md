# Walkthrough: wrong and right results, side by side

```bash
cd exp/demo
./run.sh              # build both Quaigh versions, run every step, open the page
./run.sh --no-build   # reuse existing builds; without them, steps 7 and 8 are skipped
./run.sh --no-open    # do not open the browser
./run.sh --real       # add step 9 on ibex die 1 (needs local data files that are not in the repo)
```

Everything needs Python 3, git and the full git history (step 5 runs the old converter from it). Building Quaigh also
needs Rust, clang with libclang, and cmake. The first run downloads the fork if `tools/quaigh` is missing. The page is
`out/index.html`. The circuits it used are in `out/` too, so you can open them or run the tools on them.

| Step | Wrong | Right | Code |
|---|---|---|---|
| 1 | - | Split the circuit across two dies | `reuse_exp.py` |
| 2 | Tie floating inputs to 0 or 1 | Treat them as X | `prebond_exp.py`, `fsim.py` |
| 3 | Only control incoming signals | Control incoming and observe outgoing signals | `reuse_exp.py` |
| 4 | Share a cell when the logic overlaps | Share only when it never meets | `reuse_exp.py` |
| 5 | Q and QN as separate inputs | QN = NOT(Q) | `def2bench.py` |
| 6 | Leave out every undetectable fault | Leave out only what a full set of test cells also misses | `testcov.py` made this mistake |
| 7 | Original Quaigh skips XOR faults | Fixed Quaigh | Quaigh `src/sim/fault.rs` |
| 8 | Original Quaigh can lose the solver's pattern | Fixed Quaigh | Quaigh `src/atpg.rs` |
| 9 | ibex die 1 with the old converter | With the fixed converter | `unused.py` |

In steps 1 to 5 and 7, choose a pattern and a fault to see every wire. `1→0` means 1 without the fault and 0 with it.
A fault is detected only if an output changes between a known 0 and a known 1.

Steps 1 to 8 use tiny circuits made to show each mistake, so their percentages say nothing about real designs. Steps 2
to 4 and 6 try every pattern. The page's values come from a second simple simulation, and the script stops if it
disagrees with `fsim.py`. It also stops if a wrong result no longer differs from the right one.

To try your own change, edit a circuit in `walkthrough.py` and rerun. A check may then stop the script and say why.
