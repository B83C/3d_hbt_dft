"""Fault-by-fault: transition faults detected on the pre-bond die but missed in the undivided run.
usage: tfcmp.py design die full_dir die_dir out_sites.json"""
import json, sys, glob
n, d, fd, dd, out = sys.argv[1:6]
F = json.load(open(glob.glob(f"w_tf/{fd}/*.sites.json")[0])); Dd = json.load(open(glob.glob(f"w_tf/{dd}/*.sites.json")[0]))
assert F["sites"] == Dd["sites"], "different site samples"
fdet = {tuple(x) for x in F["detected"]}; ddet = {tuple(x) for x in Dd["detected"]}
only_die = sorted(ddet - fdet); only_full = sorted(fdet - ddet)
print(f"{n} d{d} {dd}: sites {len(F['sites'])} same sample; detected full {len(fdet)} die {len(ddet)}; die-only {len(only_die)}, full-only {len(only_full)}")
json.dump(sorted({s for s, _ in only_die}), open(out, "w"))
