"""Keep the faults of a whole-design sample that sit on one die (stems on die gates or die inputs, branches on
die gates). usage: gran_filter.py bench split_die die sample.json out.json"""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prebond_exp import parse_bench
from reuse_exp import read_partition
from scale import SparseDie
bench, die_f, d, smp, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4], sys.argv[5]
i, o, g = parse_bench(bench); D = SparseDie(i, o, g, read_partition(die_f, g, i), d)
pis = set(D.pis)
keep = [f for f in json.load(open(smp)) if (f[0] in D.gates) or (len(f) == 2 and f[0] in pis)]
json.dump(keep, open(out, "w")); print(len(keep))
