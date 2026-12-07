#!/usr/bin/env python3
"""How much logic does each kept tap protect alone? After structural selection with the flip-flop rule,
a node is private to tap s if s is the only observation point it reaches (scan outputs, kept taps and
chain-observed flip-flop outputs count). Dropping s would leave those nodes unobserved.
Prints, per die, the distribution of private node counts and the share of private nodes held by the
taps with the fewest, as a guide to spending coverage slack.
usage (from exp/): private_dist.py <design>..."""
import collections, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scale import SparseDie  # noqa: E402
from prebond_exp import parse_bench  # noqa: E402
from reuse_exp import read_partition  # noqa: E402


def private_counts(D, kept, chain):
    obs = set(D.pos) | set(kept) | set(chain)
    pis = set(D.pis)
    pusers = collections.defaultdict(list)
    for g in D.order:
        for i in D.gates[g][1]:
            if i in pis:
                pusers[i].append(g)
    users = lambda n: D.users.get(n, ()) if n in D.gates else pusers.get(n, ())
    W = {}

    def witness(n):
        w = [n] if n in obs else []
        for u in users(n):
            for x in W[u]:
                if x not in w:
                    w.append(x)
                    if len(w) == 2:
                        return tuple(w)
        return tuple(w)

    for g in reversed(D.order):
        W[g] = witness(g)
    for i in D.pis:
        W[i] = witness(i)
    priv = collections.Counter()
    for n, w in W.items():
        if len(w) == 1 and w[0] in kept:
            priv[w[0]] += 1
    return {s: priv.get(s, 0) for s in kept}, sum(1 for w in W.values() if w)


for n in sys.argv[1:]:
    base = f"o3d_data/{n}"
    i, o, g = parse_bench(base + ".bench")
    die = read_partition(base + ".die", g, i)
    ffq = {l.split()[1] for l in open(base + ".iodie") if l.startswith("I ")}
    ffq -= {l.strip() for l in open(base + ".macroin")}
    for d in (0, 1):
        D = SparseDie(i, o, g, die, d)
        chain = frozenset(x for x in D.cut_out if x in ffq)
        kept = D.select_observed(50000, chain)
        pc, nobs = private_counts(D, set(kept), chain)
        v = sorted(pc.values())
        tot = sum(v)
        hist = {k: sum(x <= k for x in v) for k in (0, 1, 2, 5, 10)}
        # nodes lost if the taps with the fewest private nodes are dropped, as a share of observed nodes
        cum, lost = 0, {}
        for k, x in enumerate(v, 1):
            cum += x
            for f in (0.25, 0.5, 0.75):
                if k == int(f * len(v)):
                    lost[f] = cum
        print(f"{n} d{d}: kept {len(kept)}, private nodes {tot} of {nobs} observed | taps with <=k private: "
              + " ".join(f"{k}:{c}" for k, c in hist.items())
              + " | drop fewest 25/50/75% of taps -> lose "
              + " ".join(f"{100 * lost.get(f, 0) / nobs:.2f}%" for f in (0.25, 0.5, 0.75)) + " of observed nodes",
              flush=True)
