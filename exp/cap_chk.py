"""Does the fan-in cap of select_observed keep extra taps? Runs structural selection with the default
cap (50,000 nodes) and with 10^7 (no cap in practice) on both dies and prints taps kept and time.
usage (from exp/): cap_chk.py <design>   reads o3d_data/<design>.bench and .die"""
import sys, time; sys.path.insert(0, ".")
from scale import SparseDie
from prebond_exp import parse_bench
from reuse_exp import read_partition
n = sys.argv[1]
i, o, g = parse_bench(f"o3d_data/{n}.bench"); die = read_partition(f"o3d_data/{n}.die", g, i)
for d in (0, 1):
    D = SparseDie(i, o, g, die, d)
    for cap in (50000, 10 ** 7):
        t = time.time(); k = D.select_observed(cap)
        print(f"{n} d{d} cap {cap}: outbound {len(D.cut_out)} kept {len(k)} ({100*len(k)/len(D.cut_out):.1f}%) {time.time()-t:.0f}s", flush=True)
