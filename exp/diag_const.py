#!/usr/bin/env python3
"""How many missed faults on used logic are explained by constants (tie cells) in the UNDIVIDED
design? Constants are propagated through the full netlist only, so the split and the DFT cannot
create them. A missed fault counts as explained if
  tied:    its site is constant and the fault sets that same value (it changes nothing), or
  blocked: it has no path to an output when each gate with a constant controlling input
           (0 on AND, 1 on OR) blocks its other inputs. The fault's own site is never used as a
           blocker: if it is constant, or fans out to a constant net, the fault is left unexplained.
A constant crossing the bond becomes controllable on the receiving die, so a fault that is
untestable in the full design can be testable pre-bond. The same analysis is therefore repeated
on the die netlist with its DFT, and a fault counts as explained only if both agree. Such a fault
must never be detected (SANITY must be 0). The rest stays unexplained.
usage: diag_const.py <full bench> <workdir>..."""
import collections, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prebond_exp import parse_bench
from diag_live import live_nets

def analyse(path):
    inputs, outputs, g = parse_bench(path)
    live, users, deg = live_nets(outputs, g), collections.defaultdict(list), {}
    for n, (t, ins) in g.items():
        deg[n] = sum(i in g for i in ins)
        for i in ins: users[i].append(n)
    const, q = {}, collections.deque(n for n in g if deg[n] == 0)
    while q:
        n = q.popleft(); t, ins = g[n]; v = [const.get(i) for i in ins]; r = None
        if t == "VDD": r = 1
        elif t == "GND": r = 0
        elif t == "AND": r = 0 if 0 in v else 1 if None not in v else None
        elif t == "OR": r = 1 if 1 in v else 0 if None not in v else None
        elif t == "NOT" and v[0] is not None: r = 1 - v[0]
        elif t == "BUFF": r = v[0]
        elif t == "XOR" and None not in v: r = sum(v) % 2
        if r is not None: const[n] = r
        for u in users[n]:
            deg[u] -= 1
            if deg[u] == 0: q.append(u)

    def blocked_pin(gate, k):
        """Another input of `gate` is a constant controlling value."""
        t, ins = g[gate]
        c = {"AND": 0, "OR": 1}.get(t)
        return c is not None and any(j != k and const.get(i) == c for j, i in enumerate(ins))

    # nets from which some output is reachable through unblocked pins
    reach, st = set(), list(outputs)
    while st:
        n = st.pop()
        if n in reach: continue
        reach.add(n)
        if n in g: st.extend(i for k, i in enumerate(g[n][1]) if not blocked_pin(n, k))

    def cone_has_const(n, cap=20000):
        seen, st = set(), [n]
        while st:
            x = st.pop()
            if x in seen: continue
            seen.add(x)
            if x in const or len(seen) > cap: return True
            st.extend(users[x])
        return False

    def why(f):
        site = f[0] if len(f) == 2 else g[f[0]][1][f[1]]
        if const.get(site) == f[-1]: return "tied"
        start = f[0]
        if site in const: return None           # the fault changes a constant: blocking may not hold
        if len(f) == 3 and blocked_pin(f[0], f[1]): return "blocked"
        if start not in reach and not cone_has_const(start): return "blocked"
        return None
    return live, const, why, sum(t in ("VDD", "GND") for t, _ in g.values())

live, const, why_full, ties = analyse(sys.argv[1])
print(json.dumps(dict(constant_nets=len(const), tie_cells=ties)), flush=True)
for wd in sys.argv[2:]:
    s = [tuple(f) for f in json.load(open(wd + "/sample.json"))]
    u = {tuple(f) for f in json.load(open(wd + "/undetected.json"))}
    used = [f for f in s if f[0] in live]
    full = {f: why_full(f) for f in used}
    _, _, why_die, _ = analyse(wd + "/die_full.bench")
    die = {f: why_die(f) for f in used if full[f]}
    both = {f for f in die if die[f]}
    missed = [f for f in used if f in u]
    rest = [f for f in used if f not in both]
    print(json.dumps(dict(run=wd, used=len(used), missed=len(missed),
        explained_in_full_design=len(die), of_those_detected=sum(f not in u for f in die),
        explained_in_both=len(both), SANITY_explained_in_both_but_detected=sum(f not in u for f in both),
        missed_by_cause=dict(collections.Counter(full[f] if f in both else "unexplained" for f in missed)),
        cov_used=round(100 * (1 - len(missed) / len(used)), 2),
        cov_used_without_constant_faults=round(100 * sum(f not in u for f in rest) / len(rest), 2))), flush=True)
