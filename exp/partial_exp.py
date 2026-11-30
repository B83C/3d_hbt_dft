#!/usr/bin/env python3
"""Coverage when only a fraction of cross-die signals is instrumented (pre-bond, die 0).

For fraction f, a subset of inbound signals gets control and a subset of outbound signals
gets observation, using wrapper-cell minimization with q signals per cell (reuse_exp.wcm).
Selection: `random`, or `cone` (largest pre-bond logic cone first).

Grading is honest:
  - Quaigh generates patterns with uncontrolled inbound signals as free inputs;
  - fsim.py then grades those patterns with uncontrolled inbound signals held at X;
  - only stuck-at faults on original die gates and die inputs are counted (stems, plus
    fanout branches on original gate inputs).
"""
import argparse, json, os, random, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prebond_exp import parse_bench, cluster_partition  # noqa: E402
from reuse_exp import Die, assign, build_netlist, read_partition  # noqa: E402
from fsim import FaultSim, read_patterns  # noqa: E402


def popcount(x):
    return bin(x).count("1")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("bench")
    ap.add_argument("--part", required=True, help="cluster:S or file:PATH")
    ap.add_argument("--fracs", default="0,0.25,0.5,0.75,0.9,1.0")
    ap.add_argument("--pairs", default="", help="ctl:obs fraction pairs, e.g. 1:0.5,0.9:1; overrides --fracs")
    ap.add_argument("--select", default="cone,random")
    ap.add_argument("--q", type=int, default=4)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--die", type=int, default=0, help="die to evaluate")
    ap.add_argument("--workdir", default="work_partial")
    ap.add_argument("--x-aware", action="store_true",
                    help="pass uncontrolled inputs to quaigh as --x-inputs (needs the quaigh fork)")
    a = ap.parse_args()
    inputs, outputs, gates = parse_bench(a.bench)
    kind, arg = a.part.split(":", 1)
    die = (cluster_partition(inputs, gates, int(arg), random.Random(a.seed)) if kind == "cluster"
           else read_partition(arg, gates, inputs))
    D = Die(inputs, outputs, gates, die, a.die)
    fo = D.fanout_cones(D.cut_in + D.pis)
    fi = D.fanin_cones(D.cut_out + D.pos)
    sites = [g for g in D.gates if D.gates[g][0] not in ("VDD", "GND")] + list(D.pis)
    name = os.path.basename(a.bench).split(".")[0]
    os.makedirs(a.workdir, exist_ok=True)
    for sel in a.select.split(","):
        rng = random.Random(a.seed)
        if sel == "cone":
            ins_order = sorted(D.cut_in, key=lambda s: -popcount(fo[s]))
            outs_order = sorted(D.cut_out, key=lambda s: -popcount(fi[s]))
        else:
            ins_order, outs_order = D.cut_in[:], D.cut_out[:]
            rng.shuffle(ins_order)
            rng.shuffle(outs_order)
        pairs = ([tuple(map(float, x.split(":"))) for x in a.pairs.split(",")] if a.pairs
                 else [(f, f) for f in map(float, a.fracs.split(","))])
        for fc, fob in pairs:
            f = fc if fc == fob else None
            if sel == "random" and fc == fob and fc in (0.0, 1.0) and "cone" in a.select:
                continue  # identical to the cone rows
            t0 = time.time()
            ci = ins_order[: round(fc * len(ins_order))]
            co = outs_order[: round(fob * len(outs_order))]
            ctl, nc, _ = assign(ci, fo, D.pis, fo, "wcm", a.q, 1.0, random.Random(a.seed))
            obs, nco, _ = assign(co, fi, D.pos, fi, "wcm", a.q, 1.0, random.Random(a.seed + 1))
            text, _ = build_netlist(D, ctl, obs)
            free = [s for s in D.cut_in if s not in ctl]
            # uncontrolled inbound signals: free inputs for ATPG, X for grading
            hdr = "".join(f"INPUT({s})\n" for s in free)
            text = hdr + text
            tag = f"{name}_d{a.die}_{kind}{os.path.basename(arg)}_{sel}_c{fc:g}_o{fob:g}"
            p = os.path.join(a.workdir, tag + ".bench")
            open(p, "w").write(text)
            cmd = ["quaigh", "atpg", p, "-o", p + ".test"]
            if a.x_aware and free:
                open(p + ".x", "w").write("\n".join(free) + "\n")
                cmd += ["--x-inputs", p + ".x"]
            r = subprocess.run(cmd, capture_output=True, text=True)
            if r.returncode:
                sys.exit(r.stderr[-1500:])
            ii, oo, gg = parse_bench(p)
            pats = read_patterns(p + ".test", len(ii))
            fs = FaultSim(ii, oo, gg)
            fs.good(pats, free)
            det_x, tot = fs.coverage(sites, list(D.gates))
            fs.good(pats, [])
            det_free, _ = fs.coverage(sites, list(D.gates))
            print(json.dumps(dict(
                bench=name, die=a.die, part=a.part, select=sel, frac=f, ctl_frac=fc, obs_frac=fob, q=a.q,
                x_aware=a.x_aware,
                die_gates=len(D.gates), cut_in=len(D.cut_in), cut_out=len(D.cut_out),
                ctl_signals=len(ci), obs_signals=len(co), new_cells=nc + nco,
                patterns=len(pats), faults=tot,
                cov_x=round(100 * det_x / tot, 2),
                cov_if_free=round(100 * det_free / tot, 2),
                t_s=round(time.time() - t0, 1))), flush=True)


if __name__ == "__main__":
    main()
