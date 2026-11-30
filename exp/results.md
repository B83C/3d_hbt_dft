# Results: ITC99 two-die pre-bond sweep (2026-11-24, run on `wn`)

Coverage of die 0 in percent, relative to the fault universe of the `full` model (a dedicated
control and observe point on every cut signal). Stuck-at faults, Quaigh ATPG,
`--with-redundant-faults`. For xor and both modes, faults on the added XOR gates are subtracted as if
all were detected, so those columns are lower bounds.

| Design | S | Gates | Cut nets per gate | Die-0 cut in / out | full | none | obs | ctl | share8 | share32 | xor8 | xor32 | both8 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| b14 | 64 | 9767 | 0.224 | 1050 / 1069 | 100.0 | 6.6 | 28.3 | 49.0 | 98.0 | 96.5 | 99.9 | 99.8 | 98.0 |
| b14 | 256 | 9767 | 0.195 | 788 / 1029 | 100.0 | 4.7 | 39.7 | 15.2 | 99.6 | 98.4 | 99.9 | 99.8 | 99.5 |
| b14 | 1024 | 9767 | 0.127 | 736 / 435 | 99.3 | 18.0 | 30.6 | 67.2 | 97.8 | 96.1 | 99.3 | 99.2 | 97.7 |
| b17 | 256 | 30777 | 0.196 | 3114 / 2410 | 99.8 | 12.7 | 33.9 | 51.5 | 99.6 | 97.8 | 99.8 | 99.7 | 99.6 |
| b17 | 1024 | 30777 | 0.145 | 2078 / 1897 | 99.5 | 11.4 | 36.1 | 49.8 | 99.4 | 97.5 | 99.5 | 99.5 | 99.3 |

Modes: `none` = no DFT. `obs` / `ctl` = observe-only / control-only on every cut signal.
`shareK` = K cut inputs share one control point, full observation. `xorK` = full control,
K cut outputs XOR-compacted into one observation point. `both8` = 8:1 sharing on both sides.

## Takeaways

- **No DFT is unusable.** 5–18 % coverage. Matches the slide's claim of massive untestable logic.
- **One side alone is not enough.** Observe-only gives 28–40 %. Control-only gives 15–67 %.
- **Observation compacts almost for free.** XOR 32:1 loses at most 0.2 points versus the full wrapper.
- **Control sharing costs a little.** Random 8:1 sharing loses 0–2 points; 32:1 loses 1.5–3.5 points.
- **8:1 on both sides holds 97.7–99.6 %.** That is an 8x reduction in test cells versus a full wrapper,
  with random grouping. The 97 % target is met on these small designs.
- **The remaining hard part is timing, not count.** Shared control still needs a series element or a
  test-only driver on each cut input. That cost is not measured here.

## Limitations

- Floating inputs tied to constants, which is optimistic versus X.
- Stuck-at only. Transition-delay coverage across the bond is untested.
- Random grouping. Structure-aware grouping should do better.
- b14 and b17 are 10k and 31k gates, far from 5 M.
- The partition is BFS clusters assigned randomly, not a real 3D placer partition.
