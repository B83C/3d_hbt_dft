# Coverage with honest grading and partial instrumentation (wn, 2026-11-30)

Grading: `fsim.py`, a three-valued bit-parallel fault simulator. Uncontrolled cross-die inputs stay X.
Only stuck-at faults on original die gates and die inputs are counted: stems, plus fanout branches.
Patterns come from Quaigh, run with uncontrolled inputs as free inputs. On b14 the simulator agrees
with Quaigh within 0.2 points for fully controlled netlists.

Setup: die 0 of ITC99 b17, b20, b21, b22, KaHyPar k=1024 (hybrid-bond density) and k=16 (papers' density).
Instrumented signals use shared cells, up to 4 signals per cell (`reuse_exp.py` wcm). "cone" instruments
signals with the largest pre-bond logic cone first; "random" picks at random.

## 1. Same fraction for control and observation

Coverage with uncontrolled inputs at X. In brackets: the optimistic value if those inputs were freely controllable.

| Design | Density | Select | 0 % | 25 % | 50 % | 75 % | 90 % | 100 % |
|---|---|---|---|---|---|---|---|---|
| b17 | k1024 | cone | 1.6 (76.8) | 22.0 (89.2) | 59.3 (95.5) | 82.2 (98.7) | 91.8 (99.4) | 99.8 (99.8) |
| b17 | k1024 | random | 1.6 (76.8) | 4.2 (83.7) | 11.8 (89.8) | 41.5 (95.7) | 75.0 (98.3) | 99.8 (99.8) |
| b20 | k1024 | cone | 0.4 (54.0) | 28.4 (81.5) | 55.1 (92.2) | 79.5 (97.9) | 89.5 (99.5) | 99.9 (99.9) |
| b20 | k1024 | random | 0.4 (54.0) | 1.9 (68.3) | 13.8 (81.2) | 40.0 (91.3) | 69.3 (97.3) | 99.9 (99.9) |
| b20 | k16 | cone | 2.5 (74.6) | 22.5 (96.9) | 44.9 (99.1) | 91.2 (99.4) | 96.8 (99.4) | 99.5 (99.5) |
| b20 | k16 | random | 2.5 (74.6) | 11.4 (81.0) | 25.3 (84.5) | 47.0 (88.3) | 82.0 (94.0) | 99.5 (99.5) |
| b21 | k1024 | cone | 0.1 (55.8) | 34.7 (83.7) | 62.5 (92.3) | 81.0 (97.6) | 90.9 (99.4) | 100.0 (100.0) |
| b21 | k1024 | random | 0.1 (55.8) | 1.1 (70.3) | 10.0 (80.8) | 33.4 (90.8) | 57.7 (96.7) | 100.0 (100.0) |
| b22 | k1024 | cone | 0.4 (56.7) | 32.5 (86.2) | 59.3 (93.8) | 78.8 (98.2) | 89.8 (99.6) | 100.0 (100.0) |
| b22 | k1024 | random | 0.4 (56.7) | 1.8 (70.8) | 8.1 (82.0) | 37.4 (91.9) | 72.6 (97.2) | 100.0 (100.0) |
| b22 | k16 | cone | 8.6 (83.3) | 41.6 (97.0) | 70.2 (98.6) | 95.2 (99.5) | 98.3 (99.7) | 99.8 (99.8) |
| b22 | k16 | random | 8.6 (83.3) | 14.4 (90.5) | 25.9 (94.0) | 49.6 (96.5) | 85.9 (98.2) | 99.8 (99.8) |

## 2. Separate control and observation fractions (k=1024, cone order)

| Inputs controlled | Outputs observed | b17 | b20 | b21 | b22 |
|---|---|---|---|---|---|
| 100% | 0% | 76.9 % | 54.1 % | 55.8 % | 56.8 % |
| 100% | 25% | 89.2 % | 81.5 % | 83.7 % | 86.2 % |
| 100% | 50% | 95.5 % | 92.2 % | 92.3 % | 93.8 % |
| 100% | 75% | 98.7 % | 97.8 % | 97.6 % | 98.2 % |
| 100% | 90% | 99.4 % | 99.5 % | 99.3 % | 99.6 % |
| 90% | 100% | 91.9 % | 89.6 % | 91.2 % | 90.7 % |
| 75% | 100% | 82.8 % | 81.0 % | 83.3 % | 80.9 % |
| 50% | 100% | 63.6 % | 58.9 % | 68.3 % | 62.9 % |

## Findings

1. **Honest grading confirms the full scheme.** With every cross-die signal instrumented, coverage is
   99.8–99.97 % at hybrid-bond density and 99.5–99.8 % at the papers' density, counting only original faults.
2. **The earlier constant-tie model was very optimistic for uninstrumented inputs.** With no DFT, coverage
   under X is 0.1–8.6 %, not the 5–18 % the tie model gave in `results.md`.
3. **Control must be complete.** One uncontrolled input puts X on its whole fan-out cone. Controlling
   90 % of inputs, with full observation, gives only 90–92 %. Every inbound signal needs an injector.
4. **Observation can be pruned.** With all inputs controlled, observing the 75 % of outbound signals with the
   largest fan-in cones gives 97.6–98.7 %, which meets the 97 % target on all four designs. Observing 90 %
   gives 99.4–99.6 %. Random choice does much worse than cone order.
5. **Consequence for area.** About a quarter of the observation elements can be dropped. Each observed
   signal costs a buffer tap or an XOR compaction leaf, about 1–2.3 gate equivalents, and observation is the
   larger part of per-signal area once control is a small injector. The saving is roughly a quarter of the
   observation area. See `timing/area_study.md` (corrected 2026-11-30 to count the XOR leaves).

Caveats: stuck-at only; ITC99 designs; quaigh patterns are not targeted at the X conditions, so coverage
under X is a lower bound for that pattern set.
