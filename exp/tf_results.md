# Transition-fault coverage, launch-on-capture (wn, 2026-11-30)

Grading: `fsim.py` `tf_coverage`. V1 is Quaigh's stuck-at pattern set plus 1024 random patterns. V2 is what
the flops capture from V1 (launch-on-capture), with primary inputs held. Uncontrolled cross-die inputs stay X.
A flop on die 0 whose D net is driven from die 1 captures X. Only faults on original die gates and inputs count.
Script: `tf_exp.py`; raw rows: `tf_res/`.

| Design | Model | Stuck-at coverage | Transition coverage | Die flops with D from the other die |
|---|---|---|---|---|
| b17 | undivided | 97.62 % | 38.28 % | – |
| b17 | die0 ctl 1 obs 1 | 99.81 % | 27.78 % | 153 of 731 |
| b17 | die0 ctl 1 obs 0.75 | 98.67 % | 26.67 % | 153 of 731 |
| b20 | undivided | 98.88 % | 60.46 % | – |
| b20 | die0 ctl 1 obs 1 | 99.87 % | 33.20 % | 36 of 225 |
| b20 | die0 ctl 1 obs 0.75 | 97.84 % | 33.98 % | 36 of 225 |
| b22 | undivided | 99.01 % | 66.33 % | – |
| b22 | die0 ctl 1 obs 1 | 99.97 % | 54.72 % | 57 of 383 |
| b22 | die0 ctl 1 obs 0.75 | 98.16 % | 53.55 % | 57 of 383 |

## Findings

- **Absolute transition coverage is low even for the undivided design, 38–66 %.** These patterns were
  generated for stuck-at faults, and no open-source tool here generates transition-targeted patterns. Read
  only the gap between the undivided design and the pre-bond die.
- **Pre-bond costs 10–27 points of transition coverage** with the same pattern style, even with every
  cross-die signal instrumented: b17 38.3 → 27.8 %, b20 60.5 → 33.2 %, b22 66.3 → 54.7 %.
- **The likely causes:**
  - 13–21 % of die-0 flops have their D input driven from the other die, so they launch X.
  - An injector driven by a shared scan cell launches the same value as that cell, which correlates transitions.
- **Observation pruning costs little here.** Observing 75 % of outbound signals changes transition coverage by
  at most 1.2 points.

## What would close the gap

- Transition-targeted ATPG. This needs a commercial tool or a new open-source engine.
- Launch-on-shift, or a hold-capable wrapper on flops whose D comes from the other die.
- Dedicated rather than shared injector sources on timing-critical cross-die inputs.
