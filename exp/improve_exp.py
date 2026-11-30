#!/usr/bin/env python3
"""Overnight improvement experiments on one pre-bond die (honest X grading, Quaigh fork).

--mode share
    Control and observation sharing, every inbound and outbound signal instrumented.
    For q in --qs and method in {wcm (disjoint cones only), ovl (overlap allowed)}: report
    scan cells used, new wrapper cells, the largest number of signals one cell serves, and
    coverage. Shows how far sharing can go before coverage drops.

--mode obsgreedy
    ATPG-guided observation selection, all inbound signals controlled. Start with no outbound
    signal observed; each round, run ATPG + fault simulation, score every unobserved outbound
    signal by the undetected faults in its pre-bond fan-in cone, observe the best ones, repeat.
    Stops when coverage is within --gap points of full observation or nothing scores.
    Reports the coverage curve against the fraction of outbound signals observed.
"""
import argparse, json, os, random, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prebond_exp import parse_bench, cluster_partition  # noqa: E402
from reuse_exp import Die, assign, build_netlist, read_partition  # noqa: E402
from fsim import FaultSim, read_patterns  # noqa: E402


def load(a):
    inputs, outputs, gates = parse_bench(a.bench)
    kind, arg = a.part.split(":", 1)
    die = (cluster_partition(inputs, gates, int(arg), random.Random(a.seed)) if kind == "cluster"
           else read_partition(arg, gates, inputs))
    D = Die(inputs, outputs, gates, die, a.die)
    fo = D.fanout_cones(D.cut_in + D.pis)
    fi = D.fanin_cones(D.cut_out + D.pos)
    return D, fo, fi


def grade(D, ctl, obs, path, want_undetected=False):
    text, _ = build_netlist(D, ctl, obs)
    free = [s for s in D.cut_in if s not in ctl]
    text = "".join(f"INPUT({s})\n" for s in free) + text
    open(path, "w").write(text)
    r = subprocess.run(["quaigh", "atpg", path, "-o", path + ".test"], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"quaigh failed ({r.returncode}) on {path}: {r.stderr[-600:]}")
    ii, oo, gg = parse_bench(path)
    pats = read_patterns(path + ".test", len(ii))
    fs = FaultSim(ii, oo, gg)
    fs.good(pats, free)
    sites = [g for g in D.gates if D.gates[g][0] not in ("VDD", "GND")] + list(D.pis)
    branch = list(D.gates)
    if want_undetected:
        und = fs.undetected(sites, branch)
        total = 2 * len(sites) + sum(2 for g in branch for i in gg[g][1] if len(fs.users[i]) > 1)
        return 100 * (total - len(und)) / total, und, len(pats)
    det, tot = fs.coverage(sites, branch)
    return 100 * det / tot, None, len(pats)


def max_share(assignment):
    cnt = {}
    for s, c in assignment.items():
        cnt[c] = cnt.get(c, 0) + 1
    return max(cnt.values()) if cnt else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("bench")
    ap.add_argument("--part", required=True)
    ap.add_argument("--die", type=int, default=0)
    ap.add_argument("--mode", choices=["share", "obsgreedy"], required=True)
    ap.add_argument("--qs", default="4,8,16,32")
    ap.add_argument("--q", type=int, default=4)
    ap.add_argument("--step", type=float, default=0.05, help="obsgreedy: fraction of outbound added per round")
    ap.add_argument("--gap", type=float, default=0.2, help="obsgreedy: stop within this many points of full")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--workdir", default="work_improve")
    a = ap.parse_args()
    os.makedirs(a.workdir, exist_ok=True)
    D, fo, fi = load(a)
    name = os.path.basename(a.bench).split(".")[0]
    base = dict(bench=name, part=a.part, die=a.die, die_gates=len(D.gates),
                cut_in=len(D.cut_in), cut_out=len(D.cut_out), scan_in=len(D.pis), scan_out=len(D.pos))
    if a.mode == "share":
        for method in ("wcm", "ovl"):
            for q in map(int, a.qs.split(",")):
                t0 = time.time()
                ctl, nc, rc = assign(D.cut_in, fo, D.pis, fo, method, q, 1.0, random.Random(a.seed))
                obs, no, ro = assign(D.cut_out, fi, D.pos, fi, method, q, 1.0, random.Random(a.seed + 1))
                p = os.path.join(a.workdir, f"{name}_d{a.die}_share_{method}_q{q}.bench")
                cov, _, npat = grade(D, ctl, obs, p)
                print(json.dumps(dict(base, mode="share", method=method, q=q, new_ctl_cells=nc, new_obs_cells=no,
                                      ctl_cells_used=len(set(ctl.values())), obs_cells_used=len(set(obs.values())),
                                      max_ctl_share=max_share(ctl), max_obs_share=max_share(obs),
                                      patterns=npat, cov_x=round(cov, 2), t_s=round(time.time() - t0, 1))),
                      flush=True)
        return
    # obsgreedy
    ctl, _, _ = assign(D.cut_in, fo, D.pis, fo, "wcm", a.q, 1.0, random.Random(a.seed))
    obs_full, _, _ = assign(D.cut_out, fi, D.pos, fi, "wcm", a.q, 1.0, random.Random(a.seed + 1))
    t0 = time.time()
    full_cov, _, _ = grade(D, ctl, obs_full, os.path.join(a.workdir, f"{name}_d{a.die}_full.bench"))
    print(json.dumps(dict(base, mode="obsgreedy", round=-1, observed=len(D.cut_out),
                          obs_frac=1.0, cov_x=round(full_cov, 2), t_s=round(time.time() - t0, 1))), flush=True)
    chosen, rnd = [], 0
    step = max(1, round(a.step * len(D.cut_out)))
    while True:
        t0 = time.time()
        obs, _, _ = assign(chosen, fi, D.pos, fi, "wcm", a.q, 1.0, random.Random(a.seed + 1))
        p = os.path.join(a.workdir, f"{name}_d{a.die}_greedy_r{rnd}.bench")
        cov, und, npat = grade(D, ctl, obs, p, want_undetected=True)
        print(json.dumps(dict(base, mode="obsgreedy", round=rnd, observed=len(chosen),
                              obs_frac=round(len(chosen) / max(1, len(D.cut_out)), 4), cov_x=round(cov, 2),
                              full_cov=round(full_cov, 2), patterns=npat, t_s=round(time.time() - t0, 1))),
              flush=True)
        if cov >= full_cov - a.gap or len(chosen) == len(D.cut_out):
            break
        # bitset of die gates carrying an undetected fault (stem or branch)
        mask = 0
        for f in und:
            g = f[0]
            if g in D.bit:
                mask |= D.bit[g]
        rest = [s for s in D.cut_out if s not in set(chosen)]
        scored = sorted(((bin(fi[s] & mask).count("1"), s) for s in rest), reverse=True)
        add = [s for sc, s in scored[:step] if sc > 0]
        if not add:
            break
        chosen += add
        rnd += 1


if __name__ == "__main__":
    main()
