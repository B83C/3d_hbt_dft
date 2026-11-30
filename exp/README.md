# Pre-bond testability experiment harness

`prebond_exp.py` takes an ITC99 full-scan netlist (`bXX_C.bench`, flops already cut into
pseudo-PIs/POs), splits it into two dies at gate level, builds the pre-bond test model of die 0
under several DFT options, and runs Quaigh ATPG on each model.

Partition knob `S`: gates are grown into connected BFS clusters of about S gates, and each cluster
goes to a random die. S=1 is a fully random gate-level split. Larger S gives a coarser split with
fewer cut nets. The problem's target regime is about 0.1 cut nets per gate.

DFT modes for die 0:

| mode | cut inputs (from other die) | cut outputs (to other die) |
| --- | --- | --- |
| full | dedicated control point (new PI) | dedicated observe point (new PO) |
| none | tied to constant | unobserved |
| obs | tied to constant | dedicated observe point |
| ctl | dedicated control point | unobserved |
| xorK | dedicated control point | XOR-compacted K:1 |
| shareK | K inputs share one control point | dedicated observe point |
| bothK | K inputs share one control point | XOR-compacted K:1 |

Coverage column `cov_vs_full_universe` = detected faults / total faults of the `full` model for the
same partition, using `--with-redundant-faults` so the fault universe is not collapsed differently.

Caveats:
- Tying a floating input to a constant is optimistic. A real floating pre-bond input is X.
- Extra XOR and tie gates add a few faults of their own to the counts.
- Stuck-at only. Transition faults matter for HB timing and are not modeled.
- Random grouping for shareK / xorK. Smart grouping by structural independence should do much better.

Run on `wn`:

```bash
cd ~/git/difetto && nix develop
cd ~/research/dft/exp
python3 -I prebond_exp.py ../benchmarks/I99T/i99t/b14/b14_C.bench --sizes 256 --workdir w
```

`sweep.sh` runs b14 at S=64/256/1024 and b17 at S=256/1024 in parallel. Results land in `r_*.jsonl`.
