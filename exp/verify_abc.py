#!/usr/bin/env python3
"""Independent check of ATPG verdicts with ABC's SAT solver.
For each chosen fault, build a miter: the good circuit (fan-in of every output the fault can
reach) and a faulty copy of the fault's fan-out cone, with one output = OR of XOR(good, faulty)
over the reachable outputs. UNSAT means no input pattern detects the fault (redundant);
SAT means some pattern detects it. Full scan, so every input of the netlist is free.
usage: verify_abc.py <full bench> <workdir with sample.json, undetected.json> <n missed> <n detected> [seed]
Prints one JSON line per fault and a summary. Needs `abc` on PATH."""
import collections, json, os, random, re, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prebond_exp import parse_bench
from diag_live import live_nets

bench, wd, nmiss, ndet = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
seed = int(sys.argv[5]) if len(sys.argv) > 5 else 1
inputs, outputs, g = parse_bench(bench)
live, outs = live_nets(outputs, g), set(outputs)
users = collections.defaultdict(list)
for n, (t, ins) in g.items():
    for i in ins: users[i].append(n)
s = [tuple(f) for f in json.load(open(wd + "/sample.json"))]
u = {tuple(f) for f in json.load(open(wd + "/undetected.json"))}
rng = random.Random(seed)
miss = sorted(f for f in u if f[0] in live)
det = sorted(f for f in s if f not in u and f[0] in live)
todo = [(f, "missed") for f in rng.sample(miss, min(nmiss, len(miss)))] + \
       [(f, "detected") for f in rng.sample(det, min(ndet, len(det)))]

def tfo(start):
    seen, st = set(), list(start)
    while st:
        n = st.pop()
        if n not in seen:
            seen.add(n); st.extend(users[n])
    return seen

def tfi(nets):
    seen, st = set(), list(nets)
    while st:
        n = st.pop()
        if n not in seen:
            seen.add(n)
            if n in g: st.extend(g[n][1])
    return seen

def gate_line(name, t, ins):
    if t in ("VDD", "GND"): return f"{name} = {t.lower()}"
    return f"{name} = {t}({', '.join(ins)})"

def miter(f):
    stem = len(f) == 2
    v = f[-1]
    cone = tfo([f[0]]) if stem else tfo([f[0]])        # nets whose value can differ
    pos = sorted(n for n in cone if n in outs)
    if not pos: return None, 0
    good = tfi(pos)
    fn = lambda n: n + "__f" if n in cone else n
    L = [f"INPUT({n})" for n in inputs if n in good] + ["OUTPUT(miter__o)"]
    L += [gate_line(n, *g[n]) for n in good if n in g]
    L.append(f"const__v = {'vdd' if v else 'gnd'}")
    for n in cone:
        if stem and n == f[0]:
            L.append(f"{fn(n)} = BUFF(const__v)"); continue
        t, ins = g[n]
        ins2 = [fn(i) for i in ins]
        if not stem and n == f[0]: ins2[f[1]] = "const__v"
        L.append(gate_line(fn(n), t, ins2))
    L += [f"x__{k} = XOR({p}, {fn(p)})" for k, p in enumerate(pos)]
    L.append(f"miter__o = OR({', '.join(f'x__{k}' for k in range(len(pos)))})" if len(pos) > 1 else "miter__o = BUFF(x__0)")
    return "\n".join(L) + "\n", len(good) + len(cone)

res = collections.Counter()
tmp = tempfile.mkdtemp(prefix="vabc")
for f, kind in todo:
    text, size = miter(f)
    if text is None:
        verdict = "no_output"
    else:
        p = os.path.join(tmp, "m.bench"); open(p, "w").write(text)
        try:
            out = subprocess.run(["abc", "-c", f"read_bench {p}; strash; dsat -C 2000000"],
                                 capture_output=True, text=True, timeout=300).stdout
            verdict = "UNSAT" if "UNSATISFIABLE" in out else "SAT" if "SATISFIABLE" in out else "unknown"
        except subprocess.TimeoutExpired:
            verdict = "timeout"
    res[(kind, verdict)] += 1
    print(json.dumps(dict(fault=f, ats=kind, abc=verdict, size=size)), flush=True)
print(json.dumps({"summary": {f"{k}:{v}": c for (k, v), c in sorted(res.items())}}))
