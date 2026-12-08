#!/usr/bin/env python3
"""Pre-bond testability experiment on ITC99 full-scan (_C.bench) netlists.

Splits a combinational full-scan netlist into two dies at gate granularity,
then builds pre-bond test models of each die under several DFT options and
runs Quaigh ATPG on each.

Partition knob: gates are grouped into connected clusters of ~S gates (BFS
region growing), and each cluster is assigned to a random die. S=1 is a fully
random gate-level split; larger S gives coarser, lower-cut partitions.

Pre-bond models for one die D:
  full      cut inputs -> new PIs, cut outputs -> new POs (full wrapper bound)
  none      cut inputs tied to constants, cut outputs unobserved
  obs       cut inputs tied, cut outputs -> POs        (observation only)
  ctl       cut inputs -> PIs, cut outputs unobserved  (control only)
  xorK      full control, cut outputs XOR-compacted K:1 into one PO each
  shareK    full observation, K cut inputs share one control PI
  bothK     shareK control + xorK observation

Tying a floating input to a constant is optimistic: a real floating input is X.
"""
import argparse, collections, json, os, random, re, subprocess, sys

from nltypes import Bench, DieId, Gates, Net, Partition

GATE_RE = re.compile(r"^\s*(\S+)\s*=\s*(\w+)\s*\((.*)\)\s*$")


def parse_bench(path: str) -> Bench:
    """Read an ISCAS .bench netlist. Returns (inputs, outputs, gates) where gates maps each gate's
    output net to (TYPE, [input nets]); constants are ("VDD", []) or ("GND", [])."""
    inputs: list[Net] = []
    outputs: list[Net] = []
    gates: Gates = {}
    for line in open(path):
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        if line.startswith("INPUT("):
            inputs.append(line[6:-1].strip())
        elif line.startswith("OUTPUT("):
            outputs.append(line[7:-1].strip())
        else:
            c = re.match(r"^\s*(\S+)\s*=\s*(vdd|gnd)\s*$", line, re.I)
            if c:
                gates[c.group(1)] = (c.group(2).upper(), [])
                continue
            m = GATE_RE.match(line)
            if not m:
                raise ValueError(f"cannot parse: {line}")
            out, typ, args = m.groups()
            gates[out] = (typ.upper(), [a.strip() for a in args.split(",") if a.strip()])
    return inputs, outputs, gates


def cluster_partition(inputs: list[Net], gates: Gates, size: int, rng: random.Random) -> Partition:
    """BFS region growing over the undirected gate graph."""
    adj: dict[Net, set[Net]] = collections.defaultdict(set)
    for g, (_, ins) in gates.items():
        for i in ins:
            if i in gates:
                adj[g].add(i)
                adj[i].add(g)
    order = list(gates)
    rng.shuffle(order)
    die: Partition = {}
    seen: set[Net] = set()
    for seed in order:
        if seed in seen:
            continue
        d = rng.randrange(2)
        q, n = collections.deque([seed]), 0
        seen.add(seed)
        while q and n < size:
            g = q.popleft()
            die[g] = d
            n += 1
            for nb in adj[g]:
                if nb not in seen:
                    seen.add(nb)
                    q.append(nb)
        for g in q:  # return unassigned frontier to the pool
            seen.discard(g)
    # Pseudo-PIs (scan cells / pins) live on the die of their first consumer.
    first: dict[Net, DieId] = {}
    for g in order:
        for i in gates[g][1]:
            if i not in gates and i not in first:
                first[i] = die[g]
    for i in inputs:
        die[i] = first.get(i, 0)
    return die


def build_die(inputs: list[Net], outputs: list[Net], gates: Gates, die: Partition, d: DieId, mode: str, k: int,
              rng: random.Random) -> tuple[str, int, int, int]:
    """Pre-bond netlist of die d under DFT `mode` (see the module docstring) with sharing factor k.
    Returns (netlist text, die gates, inbound nets, outbound nets)."""
    mine = [g for g in gates if die[g] == d]
    mine_set = set(mine)
    my_pis = [i for i in inputs if die[i] == d]
    cut_in = sorted({i for g in mine for i in gates[g][1] if die.get(i) != d})
    consumers_off: dict[Net, bool] = collections.defaultdict(bool)
    for g, (_, ins) in gates.items():
        if die[g] != d:
            for i in ins:
                if die.get(i) == d:
                    consumers_off[i] = True
    out_set = set(outputs)
    cut_out = sorted(n for n in consumers_off if n in mine_set)
    my_pos = [o for o in outputs if die.get(o) == d]

    lines: list[str] = []
    new_in, new_out = list(my_pis), list(my_pos)
    rename: dict[Net, Net] = {}
    ctl = mode in ("full", "ctl") or mode.startswith(("xor", "share", "both"))
    share = mode.startswith(("share", "both"))
    if ctl and not share:
        new_in += cut_in
    elif share:
        cs = cut_in[:]
        rng.shuffle(cs)
        for gi in range(0, len(cs), k):
            p = f"__ctl{gi // k}"
            new_in.append(p)
            for s in cs[gi:gi + k]:
                rename[s] = p
    else:
        for j, s in enumerate(cut_in):
            lines.append(f"{s} = {'vdd' if j % 2 else 'gnd'}")

    obs = mode in ("full", "obs") or mode.startswith("share")
    xor = mode.startswith(("xor", "both"))
    extra = [s for s in cut_out if s not in out_set]
    if obs:
        new_out += extra
    elif xor:
        cs = extra[:]
        rng.shuffle(cs)
        for gi in range(0, len(cs), k):
            grp = cs[gi:gi + k]
            o = f"__obs{gi // k}"
            if len(grp) == 1:
                lines.append(f"{o} = BUFF({grp[0]})")
            else:
                lines.append(f"{o} = XOR({', '.join(grp)})")
            new_out.append(o)

    for g in mine:
        typ, ins = gates[g]
        lines.append(f"{g} = {typ}({', '.join(rename.get(i, i) for i in ins)})")
    text = "".join(f"INPUT({i})\n" for i in new_in) + "".join(
        f"OUTPUT({o})\n" for o in dict.fromkeys(new_out)) + "\n".join(lines) + "\n"
    return text, len(mine), len(cut_in), len(cut_out)


def run_quaigh(path: str, timeout: int) -> tuple[int, int, int]:
    """Full Quaigh ATPG on a bench file. Returns (detected faults, total faults, patterns kept)."""
    r = subprocess.run(["quaigh", "atpg", path, "-o", path + ".test", "--with-redundant-faults"],
                       capture_output=True, text=True, timeout=timeout)
    txt = r.stdout + r.stderr
    m = re.findall(r"Kept \d+ patterns, detecting (\d+)/(\d+) faults", txt)
    if not m:
        raise RuntimeError(txt[-2000:])
    pats = re.findall(r"Kept (\d+) patterns", txt)[-1]
    return int(m[-1][0]), int(m[-1][1]), int(pats)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("bench")
    ap.add_argument("--sizes", default="1,8,64,512")
    ap.add_argument("--modes", default="full,none,obs,ctl,xor8,xor32,share8,share32,both8")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--workdir", default="work")
    ap.add_argument("--timeout", type=int, default=3000)
    a = ap.parse_args()
    inputs, outputs, gates = parse_bench(a.bench)
    name = os.path.basename(a.bench).split(".")[0]
    os.makedirs(a.workdir, exist_ok=True)
    for s in map(int, a.sizes.split(",")):
        rng = random.Random(a.seed)
        die = cluster_partition(inputs, gates, s, rng)
        cut = {i for g, (_, ins) in gates.items() for i in ins if die.get(i) != die[g]}
        base: int | None = None
        for mode in a.modes.split(","):
            k = int(re.sub(r"\D", "", mode) or 1)
            text, ng, ci, co = build_die(inputs, outputs, gates, die, 0, mode, k, random.Random(a.seed))
            p = os.path.join(a.workdir, f"{name}_S{s}_{mode}.bench")
            open(p, "w").write(text)
            det, tot, pats = run_quaigh(p, a.timeout)
            if mode == "full":
                base = tot
            rec = dict(bench=name, S=s, gates=len(gates), cut_nets=len(cut),
                       cut_ratio=round(len(cut) / len(gates), 3), die_gates=ng,
                       cut_in=ci, cut_out=co, mode=mode, detected=det, faults=tot,
                       cov_vs_full_universe=round(100 * det / base, 2) if base else None,
                       patterns=pats)
            print(json.dumps(rec), flush=True)


if __name__ == "__main__":
    main()
