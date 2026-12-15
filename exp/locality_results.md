# Locality-aware sharing: how far may a shared cell reach? (2026-12-15)

Sharing (disjoint-cone, onto existing scan cells, `assign_sparse`) normally ignores placement: one cell can serve
nets from anywhere on the die. With `--share-dist d` a net may join a cell only if the cell's anchor (an existing
scan cell's location, or a new cell's first net) is within Manhattan distance d (`scale.py`, `tf_loc.py`; inbound
nets sit at their first sink, outbound nets at their driver; candidates from a d-sized grid). d = inf is the
unchanged code path. Sweep `run_dsweep_wn1.sh` on wn1, d = 1, 2, 5, 10, 20, 50, 100, 200, 500 um and inf; per die
the stuck-at scheme at its per-die budget (graded against the ceiling runs) and the at-speed recipe 1-4 (relative to
the conflict-limit-100k undivided runs). Dedicated scan cells at 7 GE (sky130 `sdfxtp_1`). Table:
`dsweep_res/table_partial.txt` (`dsana.py`: new cells / their GE per cross-die signal / stuck-at rel / at-speed rel).

Dies: ibex, aes, jpeg, ariane133 (both dies, complete) in the table below. bp_quad: wn1 went down partway, so its
stuck-at points were rerun on fs (`run_dsweep_bpq_fs.sh`, all 20 ok; `dsweep_res/bp_quad_stuckat.txt`); its
at-speed points were not rerun (their references existed only on wn1).

| d (um) | 1 | 2 | 5 | 10 | 20 | 50 | 100 | 200 | 500 | inf |
|---|---|---|---|---|---|---|---|---|---|---|
| bp_quad (2.5 mm dies), dedicated-cell GE per signal, both dies | 8.41 | 6.73 | 2.98 | 1.71 | 1.14 | 0.54 | 0.24 | 0.18 | 0.18 | 0.18 |
| bp_quad stuck-at rel, d0 / d1 (%) | 97.65 / 97.80 | 97.65 / 97.80 | 97.66 / 97.80 | 97.66 / 97.80 | 97.66 / 97.81 | 97.68 / 97.81 | 97.67 / 97.82 | 97.70 / 97.82 | 97.68 / 97.83 | 97.69 / 97.83 |

bp_quad's knee is at 100-200 um (its dies are 2.5 mm wide), coverage is flat in d, and d = inf reproduces the
per-die runs exactly (700 and 622 dedicated cells).

**bp_quad at speed and all 10 dies (2026-12-16).** wn1 came back with its full sweep intact (all 40 bp_quad points
ok; `dsweep_res/table_full.txt`). Its stuck-at cell counts equal the fs rerun at every d (e.g. 31,030 / 25,288 at
1 / 2 um on d0), so the two machines reproduce each other. bp_quad at-speed relative coverage stays 96.4-98.1 % at
every d (d0 97.1-98.1 %, d1 96.4-97.8 %), within the sampling noise of the other dies.

| d (um) | 1 | 2 | 5 | 10 | 20 | 50 | 100 | 200 | 500 | inf |
|---|---|---|---|---|---|---|---|---|---|---|
| Dedicated-cell GE per signal, 10 dies pooled (incl. bp_quad) | 8.27 | 6.87 | 3.49 | 2.05 | 1.30 | 0.61 | 0.31 | 0.26 | 0.25 | 0.25 |

| d | 1 um | 2 | 5 | 10 | 20 | 50 | 100 | 200 | 500 | inf |
|---|---|---|---|---|---|---|---|---|---|---|
| Dedicated-cell GE per signal, 8 dies pooled | 8.13 | 7.21 | 4.66 | 2.84 | 1.65 | 0.76 | 0.49 | 0.43 | 0.43 | 0.41 |
| Relative to d = inf | 19.9x | 17.6x | 11.4x | 6.9x | 4.0x | 1.8x | 1.19x | 1.06x | 1.04x | 1 |

- **Knee at 50-100 um**, i.e. 50-100x a 1 um hybrid-bond pitch. At bond-pitch locality (1-2 um) sharing is nearly
  useless: dedicated cells cost 7-8 GE per signal, about 5x the whole stuck-at scheme. By 100 um the cost is within
  0.08 GE per signal of unlimited sharing (dies: ibex 150 um wide, aes 125, jpeg 300, ariane133 1000).
- **Coverage does not depend on d.** Stuck-at relative coverage is identical at every d (disjoint-cone sharing loses
  nothing); at-speed moves within sampling noise (about +-1.5 points; jpeg d1 constant at 96.4 %).
- d = inf reproduces the corrected tables exactly (e.g. ibex d0/d1 at-speed 98.7 / 98.4 %, stuck-at 98.62 / 98.60 %).
- **Why the 8-die d = inf figure (0.41 GE) is above the 24-die figure (0.23 GE, `obs_results.md` Cost):** subset
  mix only. Same budget, same counting (cells / cross-die signals, pooled by signal): the 24-die runs restricted to
  these 8 dies give exactly 1,302 cells / 22,278 signals = 0.409 GE. The subset holds 3 of the 4 dies with the most
  dedicated cells per signal (ariane133 d1 0.84, jpeg d1 0.75 - it has no flip-flops to share - and ibex d0 0.63);
  the other 16 dies average 0.185 and bp_quad (45 % of all signals) about 0.18.
- Not in the cost: the wire each shared cell needs to reach its nets (up to d). A routed check is limitation 13.
