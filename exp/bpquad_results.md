# bp_quad, 1.17 M logic cells (preliminary, 2026-12-01)

Open3DBench's bp_quad (tcad25 placement): 932 k combinational and 238 k sequential cells, plus 220 SRAM macros. This is
not the 5 M-gate, 500 k-signal target. Corrected converter (QN = NOT(Q)), fixed Quaigh fork, `scale.py`, every inbound
signal controlled and every outbound signal observed, up to 16 signals per cell. Stuck-at faults; 100,000 sampled
faults per die, 95 % intervals. Real die 1 and the full-wrapper baselines are still running.

| Run | Inbound / outbound on the die | Fault coverage | Used logic only | Used logic, cell-pin faults only |
|---|---|---|---|---|
| Real placement, die 0 | 17,740 / 17,954 | 89.53 ± 0.19 % | 96.90 ± 0.11 % | 96.10 % |
| Re-split, die 0 | 69,250 / 66,180 | 91.02 ± 0.18 % | 98.11 ± 0.09 % | 97.55 % |
| Re-split, die 1 | 70,990 / 65,425 | 91.27 ± 0.17 % | 98.30 ± 0.08 % | 97.74 % |

The real placement has 39,814 cross-die nets (0.034 per logic cell). The re-split has 140,239 (0.120 per cell). Its log
says 0.0992 because `resplit.py` counted the converter's QN inverters as cells; that is now fixed.

- **Plain fault coverage is below 97 % on all three dies.** Real die 0 is below 97 % by every measure in the table.
- **"Used logic"** leaves out faults with no path to any output in the undivided full-scan netlist. This comes from
  connectivity, not from ATPG. Most are on flip-flop QN pins that drive nothing.
- **"Cell-pin faults only"** also leaves out faults on nets the converter creates inside cells, and on QN-inverter
  inputs. This is an approximation: input pins on single-fanout nets are not listed separately. Counting this way
  barely changes plain coverage and lowers used-logic coverage, so internal faults do not explain the shortfall.
- **Split check:** 33, 87 and 100 sampled faults have an output path in the full design but not on their own die. All
  are on flip-flop or macro outputs, with no combinational gates involved. They count as missed.
- **Not yet known:** why used faults are missed. The full-wrapper baselines grade the same fault samples to show how
  much sharing costs. SRAM read data and chip inputs are assumed controllable, and SRAM outputs can be chosen as
  control sources, which needs justification.

An earlier real die 0 figure (92.87 %) came from the invalid Q/QN model. Do not use it.
Raw rows: `scale_res/bpq_*.jsonl`, `unused_res/bp_quad_*.jsonl`, `unused_res/breakdown_*.jsonl`.
