#!/usr/bin/env python3
"""Pre-bond coverage for large dies with split ATPG (bounded memory).

Same DFT construction as partial_exp.py. The die's outputs are cut into G groups; for each
group the fan-in cone becomes a sub-netlist, Quaigh generates patterns for it, and fsim.py
grades it (uncontrolled cross-die inputs at X). A fault counts as detected if any group detects
it. Faults: stems on original die gates and inputs, plus branches on original gate inputs whose
source net fans out to more than one gate in the full die netlist.

This is a lower bound: patterns from one group are never credited for faults another group
contains but did not detect.
"""
import argparse, json, multiprocessing, os, random, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prebond_exp import parse_bench  # noqa: E402
from reuse_exp import Die, assign, build_netlist, read_partition  # noqa: E402
from fsim import FaultSim, read_patterns  # noqa: E402


def cone(gates, outs):
    seen, stack = set(), list(outs)
    while stack:
        n = stack.pop()
        if n in seen or n not in gates:
            continue
        seen.add(n)
        stack.extend(gates[n][1])
    return seen


def run_group(job):
    """ATPG and grading for one output group; returns (detected fault ids, gates, patterns)."""
    gi, grp, full_path, free, stem_sites, branch, workdir, tag = job
    free = set(free)
    ii, oo, gg = parse_bench(full_path)
    cg = cone(gg, grp)
    used = {i for g in cg for i in gg[g][1] if i not in gg} | {o for o in grp if o not in gg}
    sub_in = [i for i in ii if i in used]
    lines = [f"INPUT({i})" for i in sub_in] + [f"OUTPUT({o})" for o in grp]
    lines += [f"{g} = {gg[g][0]}({', '.join(gg[g][1])})" for g in cg]
    del gg
    sp = os.path.join(workdir, f"{tag}_g{gi}.bench")
    open(sp, "w").write("\n".join(lines) + "\n")
    r = subprocess.run(["quaigh", "atpg", sp, "-o", sp + ".test"], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"quaigh failed on group {gi} (code {r.returncode}): {r.stderr[-800:]}")
    si, so, sg = parse_bench(sp)
    pats = read_patterns(sp + ".test", len(si))
    fs = FaultSim(si, so, sg)
    fs.good(pats, [i for i in si if i in free])
    sset = set(si) | set(sg)
    det = set()
    for s in stem_sites:
        if s in sset:
            for v in (0, 1):
                if fs.detects(s, v):
                    det.add((s, v))
    for g, k in branch:
        if g in sg:
            for v in (0, 1):
                if fs.detects_branch(g, k, v):
                    det.add((g, k, v))
    return det, len(sg), len(pats)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("bench")
    ap.add_argument("--part", required=True)
    ap.add_argument("--pairs", default="1:1,1:0.75")
    ap.add_argument("--groups", type=int, default=8)
    ap.add_argument("--jobs", type=int, default=4, help="groups run in parallel")
    ap.add_argument("--q", type=int, default=4)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--workdir", default="work_split")
    a = ap.parse_args()
    os.makedirs(a.workdir, exist_ok=True)
    inputs, outputs, gates = parse_bench(a.bench)
    die = read_partition(a.part.split(":", 1)[1], gates, inputs)
    D = Die(inputs, outputs, gates, die, 0)
    fo = D.fanout_cones(D.cut_in + D.pis)
    fi = D.fanin_cones(D.cut_out + D.pos)
    pc = lambda x: bin(x).count("1")
    ins_order = sorted(D.cut_in, key=lambda s: -pc(fo[s]))
    outs_order = sorted(D.cut_out, key=lambda s: -pc(fi[s]))
    del fo, fi
    name = os.path.basename(a.bench).split(".")[0]
    orig_gates = set(D.gates)
    stem_sites = list(D.gates) + list(D.pis)
    for fc, fob in [tuple(map(float, x.split(":"))) for x in a.pairs.split(",")]:
        t0 = time.time()
        fo = D.fanout_cones(D.cut_in + D.pis)
        fi = D.fanin_cones(D.cut_out + D.pos)
        ci = ins_order[: round(fc * len(ins_order))]
        co = outs_order[: round(fob * len(outs_order))]
        ctl, _, _ = assign(ci, fo, D.pis, fo, "wcm", a.q, 1.0, random.Random(a.seed))
        obs, _, _ = assign(co, fi, D.pos, fi, "wcm", a.q, 1.0, random.Random(a.seed + 1))
        del fo, fi
        text, _ = build_netlist(D, ctl, obs)
        free = set(s for s in D.cut_in if s not in ctl)
        text = "".join(f"INPUT({s})\n" for s in sorted(free)) + text
        full_path = os.path.join(a.workdir, f"{name}_c{fc:g}_o{fob:g}_full.bench")
        open(full_path, "w").write(text)
        ii, oo, gg = parse_bench(full_path)
        users = {}
        for g, (_, ins) in gg.items():
            for i in ins:
                users[i] = users.get(i, 0) + 1
        branch = [(g, k) for g in orig_gates for k, i in enumerate(gg[g][1]) if users.get(i, 0) > 1]
        total = 2 * len(stem_sites) + 2 * len(branch)
        outs = list(oo)
        random.Random(a.seed).shuffle(outs)
        G = a.groups
        jobs = [(gi, outs[gi::G], full_path, sorted(free), stem_sites, branch, a.workdir,
                 f"{name}_c{fc:g}_o{fob:g}") for gi in range(G)]
        detected, sizes, pats_total = set(), [], 0
        with multiprocessing.Pool(a.jobs) as pool:
            for det, size, npats in pool.imap_unordered(run_group, jobs):
                detected |= det
                sizes.append(size)
                pats_total += npats
        print(json.dumps(dict(bench=name, part=a.part, ctl_frac=fc, obs_frac=fob, groups=G,
                              die_gates=len(D.gates), cut_in=len(D.cut_in), cut_out=len(D.cut_out),
                              group_gates_max=max(sizes), patterns_total=pats_total,
                              faults=total, cov_x_lower_bound=round(100 * len(detected) / total, 2),
                              t_s=round(time.time() - t0, 1))), flush=True)


if __name__ == "__main__":
    main()
