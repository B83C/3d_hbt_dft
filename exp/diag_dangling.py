#!/usr/bin/env python3
"""Explain faults with no path to any output: where does that logic end, and does the original
design (full two-die netlist, then the DEF) connect those end nets to anything?
usage: diag_dangling.py <workdir with die_full.bench, undetected.json> <full bench> <die file> <die> <def>"""
import collections, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prebond_exp import parse_bench
from reuse_exp import read_partition
wd, full, part, d, deff = sys.argv[1:6]; d = int(d)
ii, oo, g = parse_bench(wd + "/die_full.bench")
und = [tuple(f) for f in json.load(open(wd + "/undetected.json"))]
users = collections.defaultdict(list)
for n, (_, ins) in g.items():
    for i in ins: users[i].append(n)
live, st = set(), list(oo)
while st:
    n = st.pop()
    if n in live: continue
    live.add(n)
    if n in g: st.extend(g[n][1])
dead = [n for n in g if n not in live]
ends = [n for n in dead if not users[n]]
dead_faults = [f for f in und if f[0] not in live]
print(f"die gates {len(g)}, gates with no path to an output {len(dead)}, end nets {len(ends)}, "
      f"sampled faults there {len(dead_faults)}")
dead_pi = sum(1 for i in ii if i not in live); print("die inputs with no path to an output", dead_pi)
fi, fo, fg = parse_bench(full); die = read_partition(part, fg, fi)
fu, endset = collections.defaultdict(list), set(ends)
for n, (_, ins) in fg.items():
    for i in ins:
        if i in endset: fu[i].append(n)
fos = set(fo)
cat = collections.Counter()
for n in ends:
    if n in fos: cat["is an output in the full netlist"] += 1
    elif any(die[u] != d for u in fu[n]): cat["used on the OTHER die (missed cross-die signal)"] += 1
    elif fu[n]: cat["used on this die (lost in the die netlist)"] += 1
    else: cat["unused in the full netlist"] += 1
print("end nets:", dict(cat))
# what do the unused end nets connect to in the DEF?
want = {n for n in ends if not fu[n] and n not in fos and not n.startswith("_g")}
master, pins, seen = {}, collections.Counter(), 0
text = open(deff).read()
s = text.index("\nCOMPONENTS"); e = text.index("\nEND COMPONENTS")
for m in re.finditer(r"-\s+(\S+)\s+(\S+)", text[s:e]): master[m.group(1)] = re.sub(r"_(upper|bottom)$", "", m.group(2))
s = text.index("\nNETS"); e = text.index("\nEND NETS")
drv, ex = collections.Counter(), {}
for m in re.finditer(r"\n-\s+(\S+)(.*?);", text[s:e], re.S):
    net = re.sub(r"_(BOT|TOP)$", "", m.group(1))
    if net not in want: continue
    seen += 1
    cs = [(("PIN" if i == "PIN" else master.get(i, "?")), p) for i, p in re.findall(r"\(\s*(\S+)\s+(\S+)\s*\)", m.group(2))]
    key = " + ".join(sorted({f"{re.sub(r'_X[0-9]+$', '', a)}/{b}" for a, b in cs})[:4])
    drv[key] += 1; ex.setdefault(key, m.group(1))
print(f"unused end nets {len(want)}, found in the DEF {seen}; all pins they connect:")
for k, v in drv.most_common(14): print(f"  {v:7d}  {k}   e.g. {ex[k]}")
