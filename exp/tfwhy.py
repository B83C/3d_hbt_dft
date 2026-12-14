"""Classify die-only transition detections: downstream of an inbound net (injector control), upstream of a
kept tap (observation), both, or neither. usage: tfwhy.py base die F sites.json"""
import json, sys
sys.path.insert(0, ".")
from prebond_exp import parse_bench
from reuse_exp import read_partition
from scale import SparseDie
base, d, F, sf = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
i, o, g = parse_bench(base + ".bench"); part = read_partition(base + ".die", g, i)
ffd = {l.split()[0] for l in open(base + ".ff")}; mac = {l.strip() for l in open(base + ".macroin")}
D = SparseDie(i, o, g, part, d)
chain = frozenset(x for x in D.cut_out if x in ffd - mac)
taps = D.budget_drop(D.select_observed(chain), chain, F)[0] if F else D.select_observed(chain)
down = set()  # nodes downstream of an inbound net
st = [u for s in D.cut_in for u in D.users.get(s, ())]
while st:
    n = st.pop()
    if n in down: continue
    down.add(n); st.extend(D.users.get(n, ()))
up = set()  # nodes upstream of a kept tap
st = list(taps)
while st:
    n = st.pop()
    if n in up: continue
    up.add(n)
    if n in D.gates: st.extend(x for x in D.gates[n][1] if x in D.gates or x in set(D.pis))
sites = json.load(open(sf))
c = {"control+observe": 0, "control only": 0, "observe only": 0, "neither": 0}
for s in sites:
    a, b = s in down, s in up
    c["control+observe" if a and b else "control only" if a else "observe only" if b else "neither"] += 1
allsites = sorted(set(D.order))
base_down = sum(s in down for s in allsites) / len(allsites); base_up = sum(s in up for s in allsites) / len(allsites)
print(f"{base} d{d}: {len(sites)} die-only sites: {c}; for reference, all die gates: {100*base_down:.0f} % downstream of inbound, {100*base_up:.0f} % upstream of a tap")
