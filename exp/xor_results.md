# Quaigh skips some XOR faults (2026-12-01)

## Fixed in the fork (commits `23fe7d8` and `9d3a7bb`)

Checking the fault skipping against all 64 patterns of 3,000 small random networks found **two** bugs, both from upstream:
1. XOR input faults were skipped (described below).
2. When an AND-like gate reads a signal through an inversion, the wrong one of the driver's two output faults was skipped.

Both are fixed, and the test now passes. The other new tests check the fault-cone search and X handling on 60 random
networks each. They passed before and after the fixes. The b14 result is unchanged.

The same comparison with the fixed Quaigh, whose default fault list is compared with skipping nothing
(`xor_res/xorcheck_fixed.jsonl`):

| Netlist | Missed only because of skipping, before | After the fixes | Graded coverage, before | After |
|---|---|---|---|---|
| aes_d0_share_wcm_q4 | 1 | 0 | 94.07 % | 94.07 % |
| aes_d1_share_wcm_q4 | 1 | 0 | 99.36 % | 99.37 % |
| ibex_d0_share_wcm_q4 | 0 | 0 | 97.03 % | 97.03 % |
| ibex_d1_share_wcm_q4 | 69 | 0 | 98.06 % | 98.14 % |

On these four dies, skipping now loses nothing that `fsim.py` grades. The "before" column covers both bugs together;
their effects were not measured separately. **Only `night_results.md` has been rerun since; other published
results still use the old Quaigh**, so their small differences stay provisional. A fault is still only shown to be untestable if Quaigh targets it
(or a fault equivalent to it) and proves it, which needs per-fault results that Quaigh does not write yet.

---

## Before the fixes

To save work, Quaigh drops faults it believes other faults cover (`redundant_faults` in `src/sim/fault.rs`). For XOR
gates this is wrong: it drops input faults, and sometimes faults in the gate driving that input, as if tests for the
output covered them. Upstream Quaigh does this, and our fork did until `23fe7d8`. Quaigh can report 100 % and still miss testable
faults, and the fork's check that every targeted fault is accounted for cannot see faults that were never targeted.

`xorcheck.py` generates patterns for the same netlist twice, with the default fault list and with
`--with-redundant-faults` (nothing skipped), and grades both with `fsim.py`. The first two rows are tiny test circuits.
The others are the aes and ibex dies with up to 4 signals per shared cell. Faults on added test logic are counted, so
these coverages are not comparable with other tables.

| Netlist | XOR gates | Graded coverage, default | Graded coverage, nothing skipped | Faults missed only by the default |
|---|---|---|---|---|
| xor2 | 1 | 83.33 % | 100.00 % | 1 of 6 |
| andorxor | 1 | 78.57 % | 100.00 % | 3 of 14 |
| aes_d0_share_wcm_q4 | 1,177 | 94.07 % | 94.07 % | 1 of 54,488 |
| aes_d1_share_wcm_q4 | 681 | 99.36 % | 99.37 % | 1 of 111,068 |
| ibex_d1_share_wcm_q4 | 752 | 98.06 % | 98.14 % | 69 of 83,728 |
| ibex_d0_share_wcm_q4 | 1,054 | 97.03 % | 97.03 % | 0 of 103,230 |

- On these four dies the loss is 0 to 69 faults, at most 0.08 points (ibex die 1). **It is not measured on bp_quad or
  ITC99.**
- The largest loss, 69 faults, is comparable to the differences we attribute to sharing (tens of faults per die), so
  those differences need a rerun before they are treated as exact.
- `fsim.py` grades XOR faults separately, so its coverage can only be too low because of this. Coverage reported by
  Quaigh itself can be too high.
- "Proven undetectable" applies only to faults Quaigh targets. In runs made before the fix, ATPG is not complete, and a
  fault missed by the patterns is not shown to be untestable. Faults excluded by `testcov.py` may include testable ones.
- Workaround for older builds: `--with-redundant-faults` (1.1 to 1.6 times slower on these four dies).
