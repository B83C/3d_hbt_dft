#!/usr/bin/env python3
"""Launch-on-capture transition-fault coverage, pre-bond die 0 against the undivided design.

Patterns: Quaigh stuck-at patterns plus random patterns as V1; V2 comes from the circuit's
own capture (launch-on-capture). Uncontrolled cross-die inputs stay X in both frames. A flop
whose D net is not on die 0 captures X. New wrapper cells hold their V1 value.
"""
import argparse, json, os, random, re, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prebond_exp import parse_bench  # noqa: E402
from reuse_exp import Die, assign, build_netlist, read_partition  # noqa: E402
from fsim import FaultSim, read_patterns  # noqa: E402


def dff_map(seq_bench):
    """{Q_SCAN_IN input name: D net name} from the sequential ITC99 netlist."""
    m = {}
    for line in open(seq_bench):
        r = re.match(r"\s*(\S+)\s*=\s*DFF\((\S+)\)", line)
        if r:
            m[r.group(1) + "_SCAN_IN"] = r.group(2)
    return m


def patterns_for(path, n_inputs, n_random, seed):
    r = subprocess.run(["quaigh", "atpg", path, "-o", path + ".test"], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr[-1500:])
    pats = read_patterns(path + ".test", n_inputs)
    rng = random.Random(seed)
    pats += ["".join(rng.choice("01") for _ in range(n_inputs)) for _ in range(n_random)]
    return pats


def run_model(path, sites, branch, xs, loc, n_random, seed):
    ii, oo, gg = parse_bench(path)
    pats = patterns_for(path, len(ii), n_random, seed)
    fs = FaultSim(ii, oo, gg)
    fs.good(pats, xs)
    sa, tot = fs.coverage(sites, branch)
    tf, ttot = fs.tf_coverage(pats, xs, loc, sites, branch)
    return dict(patterns=len(pats), sa_cov=round(100 * sa / tot, 2), tf_cov=round(100 * tf / ttot, 2),
                faults=tot)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("comb_bench")
    ap.add_argument("seq_bench")
    ap.add_argument("--part", required=True)
    ap.add_argument("--pairs", default="1:1,1:0.75")
    ap.add_argument("--q", type=int, default=4)
    ap.add_argument("--random", type=int, default=1024)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--workdir", default="work_tf")
    a = ap.parse_args()
    os.makedirs(a.workdir, exist_ok=True)
    inputs, outputs, gates = parse_bench(a.comb_bench)
    dmap = dff_map(a.seq_bench)
    name = os.path.basename(a.comb_bench).split(".")[0]
    # reference: undivided design, every flop captures its own D
    t0 = time.time()
    ref = run_model(a.comb_bench, list(gates) + list(inputs), list(gates), [], dmap, a.random, a.seed)
    print(json.dumps(dict(bench=name, model="undivided", **ref, t_s=round(time.time() - t0, 1))), flush=True)
    die = read_partition(a.part.split(":", 1)[1], gates, inputs)
    D = Die(inputs, outputs, gates, die, 0)
    fo = D.fanout_cones(D.cut_in + D.pis)
    fi = D.fanin_cones(D.cut_out + D.pos)
    pc = lambda x: bin(x).count("1")
    ins_order = sorted(D.cut_in, key=lambda s: -pc(fo[s]))
    outs_order = sorted(D.cut_out, key=lambda s: -pc(fi[s]))
    sites = list(D.gates) + list(D.pis)
    for fc, fob in [tuple(map(float, x.split(":"))) for x in a.pairs.split(",")]:
        t0 = time.time()
        ci = ins_order[: round(fc * len(ins_order))]
        co = outs_order[: round(fob * len(outs_order))]
        ctl, _, _ = assign(ci, fo, D.pis, fo, "wcm", a.q, 1.0, random.Random(a.seed))
        obs, _, _ = assign(co, fi, D.pos, fi, "wcm", a.q, 1.0, random.Random(a.seed + 1))
        text, _ = build_netlist(D, ctl, obs)
        free = [s for s in D.cut_in if s not in ctl]
        text = "".join(f"INPUT({s})\n" for s in free) + text
        p = os.path.join(a.workdir, f"{name}_c{fc:g}_o{fob:g}.bench")
        open(p, "w").write(text)
        ii, oo, _ = parse_bench(p)
        outset = set(oo)
        loc = {}
        for q_in in ii:
            if q_in in dmap:
                d = dmap[q_in]
                xname = f"__x_{d}"
                loc[q_in] = xname if xname in outset else (d if (d in D.gates or d in D.pis) else None)
        r = run_model(p, sites, list(D.gates), free, loc, a.random, a.seed)
        print(json.dumps(dict(bench=name, model=f"die0 ctl {fc:g} obs {fob:g}", part=a.part,
                              cut_in=len(D.cut_in), cut_out=len(D.cut_out),
                              flops_on_die=sum(1 for q in ii if q in dmap),
                              flops_d_off_die=sum(1 for q in ii if q in dmap and loc[q] is None),
                              **r, t_s=round(time.time() - t0, 1))), flush=True)


if __name__ == "__main__":
    main()
