#!/usr/bin/env python3
"""Launch-on-capture transition-fault ATPG through Quaigh, for the undivided design and a pre-bond die.

Quaigh has no transition-fault mode, so each sampled site is turned into a stuck-at target on a netlist
unrolled over two clock cycles:
- Frame 1 (f1_*) is the scan-loaded state V1. Frame 2 (f2_*) is the capture cycle: each flip-flop state
  bit takes frame 1's value of its D net (the .ff map), every other input holds its frame-1 value (chip
  inputs, SRAM read data, pre-bond injector cells), and inputs with no driver stay X in both frames.
  Only frame 2's outputs are observed.
- Slow-to-rise on net s: frame-2 users of s read m = OR(AND(f2_s, NOT f1_s), AND(f2_s, f1_s)), which
  equals f2_s; stuck-at-0 on the first AND changes m exactly when s rises (0 in V1, 1 in V2), so it is
  the transition fault. Slow-to-fall is the dual: m = AND(OR(f2_s, NOT f1_s), OR(f2_s, f1_s)), stuck-at-1
  on the first OR. Rising and falling targets go into two separate netlists.
Patterns come back as V1 (frame-1 inputs) and are graded independently with FaultSim.tf_coverage on the
original netlist, which also checks the encoding.

Modes: --full grades the undivided full-scan design; otherwise the pre-bond die is built as in
scale.py (shared injectors, rules 1-2, optional --tap-budget) and graded with the same sites.
Only stem faults on die gates and die inputs are sampled.

usage (from exp/): tf_loc.py o3d_data/ibex --die 0 [--full] [--tap-budget 0.01] [--sites 2000] [--workdir w_tf]
"""
import argparse, json, os, random, re, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prebond_exp import parse_bench  # noqa: E402
from reuse_exp import build_netlist, read_partition  # noqa: E402
from fsim import FaultSim, read_patterns  # noqa: E402
from scale import SparseDie, assign_sparse, net_locations  # noqa: E402
from nltypes import Gates, Net  # noqa: E402


def unroll(inputs: list[Net], outputs: list[Net], gates: Gates, loc: dict[Net, Net | None], xs: set[Net],
           sites: list[Net], rise: bool, launch: frozenset[Net] = frozenset()) -> tuple[str, list[Net], list[tuple[Net, int]], list[Net]]:
    """Two-frame netlist with one transition target per site. Returns (bench text, frame-1 input order,
    stuck-at targets, X inputs). `loc`: flip-flop input -> D net (None: X in frame 2). Inputs in `launch`
    (injector cells that can apply a second value) get their own frame-2 input."""
    names = set(gates) | set(inputs)
    L: list[str] = []
    ins: list[Net] = [f"f1_{i}" for i in inputs]
    xin = [f"f1_{i}" for i in inputs if i in xs]
    for i in inputs:  # frame-2 inputs
        if i in xs:
            ins.append(f"f2_{i}"); xin.append(f"f2_{i}")
        elif i in launch:
            ins.append(f"f2_{i}")
        elif i in loc:
            src = loc[i]
            if src is not None and src in names:
                L.append(f"f2_{i} = BUFF(f1_{src})")
            else:
                ins.append(f"f2_{i}"); xin.append(f"f2_{i}")
        else:
            L.append(f"f2_{i} = BUFF(f1_{i})")
    tgt: dict[Net, str] = {}
    targets: list[tuple[Net, int]] = []
    for s in sites:  # m_s replaces f2_s for every frame-2 reader
        n1, a, b, m = f"tn_{s}", f"ta_{s}", f"tb_{s}", f"tm_{s}"
        L.append(f"{n1} = NOT(f1_{s})")
        if rise:
            L += [f"{a} = AND(f2_{s}, {n1})", f"{b} = AND(f2_{s}, f1_{s})", f"{m} = OR({a}, {b})"]
            targets.append((a, 0))
        else:
            L += [f"{a} = OR(f2_{s}, {n1})", f"{b} = OR(f2_{s}, f1_{s})", f"{m} = AND({a}, {b})"]
            targets.append((a, 1))
        tgt[s] = m
    for f in ("f1_", "f2_"):
        for g, (t, a_) in gates.items():
            if t in ("VDD", "GND"):
                L.append(f"{f}{g} = {t.lower()}")
            else:
                src = [(tgt.get(x, f"f2_{x}") if f == "f2_" else f"f1_{x}") for x in a_]
                L.append(f"{f}{g} = {t}({', '.join(src)})")
    outs = [tgt.get(o, f"f2_{o}") for o in outputs]
    text = "".join(f"INPUT({i})\n" for i in ins) + "".join(f"OUTPUT({o})\n" for o in dict.fromkeys(outs)) + "\n".join(L) + "\n"
    return text, [f"f1_{i}" for i in inputs], targets, xin


def atpg(text: str, targets: list[tuple[Net, int]], xin: list[Net], path: str, limit: int) -> tuple[str, list[str], int]:
    """Run Quaigh on the unrolled netlist for the given stuck-at targets; returns (path, raw patterns,
    targets aborted at the conflict limit)."""
    open(path, "w").write(text)
    open(path + ".faults", "w").write("".join(f"{n} {v}\n" for n, v in targets))
    cmd = ["quaigh", "atpg", path, "-o", path + ".test", "--faults-file", path + ".faults", "--conflict-limit", str(limit)]
    if xin:
        open(path + ".xin", "w").write("".join(x + "\n" for x in xin))
        cmd += ["--x-inputs", path + ".xin"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"quaigh failed: {r.stderr[-800:]}")
    m = re.search(r"Aborted at the conflict limit[^:]*: (\d+)", r.stdout)
    ui, _, _ = parse_bench(path)
    return path, read_patterns(path + ".test", len(ui)), int(m.group(1)) if m else 0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("base", help="o3d_data/<design>: reads .bench .die .iodie .macroin .ff")
    ap.add_argument("--die", type=int, default=0)
    ap.add_argument("--full", action="store_true", help="undivided full-scan design")
    ap.add_argument("--tap-budget", type=float, default=0.0)
    ap.add_argument("--no-select", action="store_true", help="pre-bond: tap every outbound net (no rules 1-3)")
    ap.add_argument("--launch", action="store_true",
                    help="pre-bond: injector cells apply an independent second value (enhanced scan); default: hold")
    ap.add_argument("--ffd-inject", action="store_true",
                    help="pre-bond: flip-flops whose D comes from the other die get an injector there (capture a "
                         "controllable value); default: they capture X")
    ap.add_argument("--share-ff-only", action="store_true",
                    help="pre-bond: inbound nets share only flip-flop scan cells (which launch at capture), never chip "
                         "inputs or SRAM read data (which hold); default: any die input")
    ap.add_argument("--no-ff-chain", action="store_true",
                    help="pre-bond: rule 2 off (tap outbound nets driven by a flip-flop Q too)")
    ap.add_argument("--sites", type=int, default=2000)
    ap.add_argument("--sites-file", help="grade these sites (JSON list) instead of a random sample")
    ap.add_argument("--share-dist", type=float, default=float("inf"),
                    help="pre-bond: sharing only within this Manhattan distance (um), as scale.py --share-dist")
    ap.add_argument("--q", type=int, default=16, help="pre-bond: at most q inbound nets share one cell (1: no sharing)")
    ap.add_argument("--tag", default="", help="suffix for output names")
    ap.add_argument("--limit", type=int, default=10000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--workdir", default="w_tf")
    a = ap.parse_args()
    os.makedirs(a.workdir, exist_ok=True)
    t0 = time.time()
    inputs, outputs, gates = parse_bench(a.base + ".bench")
    part = read_partition(a.base + ".die", gates, inputs)
    ffd = {l.split()[0]: l.split()[1] for l in open(a.base + ".ff")}
    mac = {l.strip() for l in open(a.base + ".macroin")}
    D = SparseDie(inputs, outputs, gates, part, a.die)
    rng = random.Random(a.seed)
    pool = sorted(set(D.order) | {i for i in D.pis if i in D.users})
    sites = sorted(rng.sample(pool, min(a.sites, len(pool))))
    if a.sites_file:  # e.g. a whole-design sample: keep the sites on this die (all of them in --full mode)
        want = set(json.load(open(a.sites_file)))
        sites = sorted(want) if a.full else sorted(want & set(pool))
    tag = os.path.basename(a.base) + f"_d{a.die}_" + ("full" if a.full else ("all" if a.no_select else f"tb{a.tap_budget}"))
    rename: dict[Net, Net] = {}
    ctl: dict[Net, str] = {}
    new_cells = 0
    new_obs = 0
    if a.full:
        ci, co, cg = inputs, outputs, gates
        loc: dict[Net, Net | None] = {q: d for q, d in ffd.items()}
        xs: set[Net] = set()
    else:
        ffq = set(ffd) - mac
        chain = frozenset() if a.no_ff_chain else frozenset(x for x in D.cut_out if x in ffq)
        r = random.Random(a.seed)
        srcs = [p for p in D.pis if p in ffd and p not in mac] if a.share_ff_only else D.pis
        place: dict[str, tuple[int, int]] | None = None
        dmax = float("inf")
        if a.share_dist != float("inf"):
            place = net_locations(D, a.base + ".xy", a.base + ".ioxy", list(gates))
            dmax = a.share_dist * 2000
            tag += f"_sd{a.share_dist:g}"
        ctl, nc, cu = assign_sparse(D.cut_in, D.fanout_cone, srcs, D.fanout_cone, a.q, 16, 5000, r, place, dmax)
        new_cells = sum(1 for c in set(ctl.values()) if c.startswith("__wc"))
        if a.share_ff_only:
            tag += "_ffshare"
        if a.no_ff_chain:
            tag += "_norule2"
        if a.q != 16:
            tag += f"_q{a.q}"
        if a.no_select:
            outs = list(D.cut_out)
        else:
            outs = D.select_observed(chain)
            if a.tap_budget:
                outs = D.budget_drop(outs, chain, a.tap_budget)[0]
        obs, no_, _ = assign_sparse(outs, D.fanin_cone, D.pos, D.fanin_cone, 16, 16, 5000, r, place, dmax)
        new_obs = no_
        text, _ = build_netlist(D, ctl, obs)
        p = os.path.join(a.workdir, tag + ".die.bench")
        open(p, "w").write(text)
        ci, co, cg = parse_bench(p)
        cset = set(ci) | set(cg)
        rename = {s: ("__ci" + c[4:] if c.startswith("__wc") else c) for s, c in ctl.items()}
        loc = {}
        for q, d in ffd.items():
            if q in cset:
                d2 = rename.get(d, d)
                loc[q] = d2 if d2 in cset else None
        xs = {i for i in ci if i in set(D.cut_in) and i not in ctl}
    launch: frozenset[Net] = frozenset()
    if a.launch and not a.full:  # every injector source launches: new cells and shared die inputs that are not flops
        launch = frozenset(i for i in ci if i.startswith("__ci")) | frozenset(
            rename[s] for s in ctl if rename[s] in set(ci) and rename[s] not in loc)
    if launch:
        tag += "_launch"
    if a.ffd_inject and not a.full:
        ffx = frozenset(q for q, d in loc.items() if d is None)
        launch = launch | ffx
        tag += "_ffd"
        print(f"flip-flops with D from the other die: {len(ffx)} of {len(loc)}", file=sys.stderr)
    tag += a.tag
    res: dict[str, object] = dict(design=os.path.basename(a.base), die=a.die, mode=tag.split(f"_d{a.die}_")[1], sites=len(sites),
                                  new_ctl_cells=(None if a.full else new_cells), new_obs_cells=(None if a.full else new_obs),
                                  gates=len(cg), inputs=len(ci))
    fs = FaultSim(ci, co, cg)
    xin_orig = [i for i in ci if i in xs]
    tot_det = tot = 0
    found: list[list[object]] = []
    for rise in (True, False):
        text, f1order, targets, xin = unroll(ci, co, cg, loc, xs, sites, rise, launch)
        path, pats, nab = atpg(text, targets, xin, os.path.join(a.workdir, f"{tag}_{'r' if rise else 'f'}.bench"), a.limit)
        ui, _, _ = parse_bench(path)
        pos = {n: k for k, n in enumerate(ui)}
        v1 = ["".join(p[pos[f"f1_{i}"]] for i in ci) for p in pats]
        if not pats:
            pats = ["0" * len(ui)]
            v1 = ["0" * len(ci)]
        v2l = {}
        for i in launch:  # frame-2 values of launching injectors, as (one, zero) masks
            one = zero = 0
            for k, p in enumerate(pats):
                c = p[pos[f"f2_{i}"]]
                if c == "1": one |= 1 << k
                elif c == "0": zero |= 1 << k
            v2l[i] = (one, zero)
        # grade the polarity just targeted (as FaultSim.tf_coverage): rising sites need 0 in V1
        det = 0
        v1v = fs.good(v1, xin_orig)
        init = {n: v for n, v in v1v.items()}
        inval = {}
        for name in fs.inputs:
            if name in xs:
                continue
            if name in launch:
                inval[name] = v2l[name]
            elif name in loc:
                src = loc[name]
                inval[name] = v1v.get(src, (0, 0)) if src is not None else (0, 0)
            else:
                inval[name] = v1v[name]
        fs.good_vals(inval, fs.P)
        for s in sites:
            i1, i0 = init[s]
            need = i0 if rise else i1
            if need and (fs.detects(s, 0 if rise else 1) & need):
                det += 1
                found.append([s, 0 if rise else 1])
        res["rise" if rise else "fall"] = dict(targets=len(targets), patterns=len(pats), detected=det, aborted=nab)
        tot_det += det; tot += len(sites)
    res["tf_cov"] = round(100 * tot_det / tot, 2)
    res["t"] = round(time.time() - t0, 1)
    print(json.dumps(res), flush=True)
    json.dump(dict(sites=sites, detected=found), open(os.path.join(a.workdir, tag + ".sites.json"), "w"))


if __name__ == "__main__":
    main()
