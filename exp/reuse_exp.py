#!/usr/bin/env python3
"""Reproduce scan-cell reuse baselines for pre-bond test (papers 13 and 11).

Model: ITC99 full-scan combinational netlist (bXX_C.bench). Every INPUT is a scan
cell output or primary input (PPI); every OUTPUT is a scan cell input or
primary output (PPO). The netlist is split into two dies; die 0 is evaluated.

Cross-die signals on die 0:
  inbound  (cut_in):  driven on die 1, used on die 0 -> needs control pre-bond
  outbound (cut_out): driven on die 0, used on die 1 -> needs observation pre-bond

Reuse primitives, as in Li & Xiang (ICCD'10) and Agrawal & Chakrabarty (ITC'13):
  control:     inbound s gets its value from an existing PPI j through a pre-bond
               MUX. Allowed if fan-out cones of s and j are disjoint.
  observation: outbound s is XORed into an existing PPO o. Allowed if fan-in
               cones of s and o are disjoint.
  A signal with no compatible existing cell gets a new wrapper cell. New cells may
  be shared by several signals whose cones are pairwise disjoint (Agrawal).

Methods:
  lx      Li & Xiang greedy: each existing cell used at most once; hardest signal
          first; pick the candidate cell with the most conflicts.
  wcm     Agrawal-style clique partitioning (greedy, DSatur-like order): cells are
          bins; a bin's cone grows as members join; at most q signals per bin;
          only a fraction p of existing cells is eligible.
  ovl     as wcm but ignoring the disjoint-cone rule (overlapping cones may share a cell),
          relying on ATPG and fault simulation to show what coverage is lost.
  full    one dedicated wrapper cell per cross-die signal (reference).

In the combinational model the pre-bond MUX is a rename: s is replaced by j.
"""
import argparse, collections, json, math, os, random, re, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prebond_exp import parse_bench, cluster_partition, run_quaigh  # noqa: E402
from nltypes import DieId, Gates, Net, Partition  # noqa: E402
from typing import TYPE_CHECKING  # noqa: E402

if TYPE_CHECKING:
    from scale import SparseDie

BitCone = int
"""Die gates as a bitset: bit k set for the gate at topological position k (Die.bit)."""
Cell = str
"""A scan cell (existing die input or output) or a new wrapper cell, named __wc<k>."""


def read_partition(path: str, gates: Gates, inputs: list[Net]) -> Partition:
    """KaHyPar/hMetis style: one die id per line, in the order of `gates`. Returns net -> die id.
    Chip inputs take the die of their first user. If <path>.iodie exists (written by def2bench.py),
    its "I <net> <die>" lines place pseudo inputs (flip-flop Q, SRAM read data) on their cell's die, and
    its output lines go to die["__outdie__"], the die of each pseudo output's flip-flop."""
    ids = [int(x) for x in open(path).read().split()]
    order = list(gates)
    die: Partition = dict(zip(order, ids))
    first: dict[Net, DieId] = {}
    for g in order:
        for i in gates[g][1]:
            if i not in gates and i not in first:
                first[i] = die[g]
    for i in inputs:
        die[i] = first.get(i, 0)
    iod = re.sub(r"\.die$", ".iodie", path)
    if iod != path and os.path.exists(iod):
        # flip-flop pseudo inputs and outputs live on the die of their flip-flop
        outdie: dict[Net, DieId] = {}
        for line in open(iod):
            k, n, d = line.split()
            if k == "I":
                die[n] = int(d)
            else:
                outdie[n] = int(d)
        die["__outdie__"] = outdie
    return die


def write_hgr(path: str, inputs: list[Net], gates: Gates) -> None:
    """Hypergraph: one hyperedge per net (driver + sinks), vertices = gates."""
    idx = {g: k + 1 for k, g in enumerate(gates)}
    sinks: dict[Net, list[int]] = collections.defaultdict(list)
    for g, (_, ins) in gates.items():
        for i in ins:
            sinks[i].append(idx[g])
    edges: list[list[int]] = []
    for net, s in sinks.items():
        pins = set(s)
        if net in idx:
            pins.add(idx[net])
        if len(pins) > 1:
            edges.append(sorted(pins))
    with open(path, "w") as f:
        f.write(f"{len(edges)} {len(gates)}\n")
        for e in edges:
            f.write(" ".join(map(str, e)) + "\n")


class Die:
    """One die with per-gate bitset cones (small netlists only; scale.SparseDie is the large-scale
    version and shares the meaning of pis, pos, cut_in and cut_out)."""

    def __init__(self, inputs: list[Net], outputs: list[Net], gates: Gates, die: Partition, d: DieId):
        self.gates: Gates = {g: v for g, v in gates.items() if die[g] == d}
        self.pis = [i for i in inputs if die[i] == d]
        self.pos = [o for o in outputs if die.get(o) == d]
        self.cut_in = sorted({i for g in self.gates for i in self.gates[g][1] if die.get(i) != d})
        off: set[Net] = set()  # this die's nets read on the other die
        for g, (_, ins) in gates.items():
            if die[g] != d:
                off.update(i for i in ins if die.get(i) == d)
        po_set = set(outputs)
        outdie: dict[Net, DieId] = die.get("__outdie__", {})
        # a pseudo output belongs to the die of its flip-flop, not of its driver
        # (a flip-flop whose D is driven from the other die is skipped: pre-bond it would only
        # capture its own injector's value)
        self.pos = [o for o in outputs if outdie.get(o, die.get(o)) == d
                    and (o in self.gates or o in self.pis)]
        cross_po = {o for o in outputs if o in self.gates and outdie.get(o, d) != d}
        # Outbound nets: driven on this die (by a gate or by a die input such as a flip-flop Q or a
        # chip input) and used on the other. Nets driven by die inputs were left out before 2026-12-03,
        # which left their faults unobserved and undercounted the cross-die signals.
        pis_set = set(self.pis)
        self.cut_out = sorted({n for n in off if (n in self.gates or n in pis_set) and n not in po_set} | cross_po)
        # gate index for bitsets
        self.order = self._topo()
        self.bit: dict[Net, BitCone] = {g: 1 << k for k, g in enumerate(self.order)}
        self.fanout: dict[Net, list[Net]] = collections.defaultdict(list)  # net -> die gates reading it
        for g in self.order:
            for i in self.gates[g][1]:
                self.fanout[i].append(g)

    def _topo(self) -> list[Net]:
        """Kahn's algorithm over this die's gates."""
        indeg: dict[Net, int] = {}
        users: dict[Net, list[Net]] = collections.defaultdict(list)
        for g, (_, ins) in self.gates.items():
            deps = [i for i in ins if i in self.gates]
            indeg[g] = len(deps)
            for i in deps:
                users[i].append(g)
        q = collections.deque(g for g, n in indeg.items() if n == 0)
        out: list[Net] = []
        while q:
            g = q.popleft()
            out.append(g)
            for u in users[g]:
                indeg[u] -= 1
                if indeg[u] == 0:
                    q.append(u)
        assert len(out) == len(self.gates), "combinational loop"
        return out

    def fanout_cones(self, sources: list[Net]) -> dict[Net, BitCone]:
        """Bitset of die gates reachable from each source net."""
        memo: dict[Net, BitCone] = {}
        for g in reversed(self.order):
            c = self.bit[g]
            for u in self.fanout[g]:
                c |= memo[u]
            memo[g] = c
        res: dict[Net, BitCone] = {}
        for s in sources:
            c = 0
            for u in self.fanout[s]:
                c |= memo[u]
            res[s] = c
        return res

    def fanin_cones(self, sinks: list[Net]) -> dict[Net, BitCone]:
        """Bitset of die gates in the transitive fan-in of each sink net."""
        memo: dict[Net, BitCone] = {}
        for g in self.order:
            c = self.bit[g]
            for i in self.gates[g][1]:
                if i in memo:
                    c |= memo[i]
            memo[g] = c
        return {s: memo.get(s, 0) for s in sinks}


def assign(signals: list[Net], cones: dict[Net, BitCone], cells: list[Cell], cell_cones: dict[Cell, BitCone],
           method: str, q: int, p: float, rng: random.Random) -> tuple[dict[Net, Cell], int, int]:
    """Return (assignment signal->cell, number of new cells, reused existing cells)."""
    cells = list(cells)
    rng.shuffle(cells)
    eligible = cells[: int(round(p * len(cells)))] if method in ("wcm", "ovl") else cells
    bins = {c: cell_cones[c] for c in eligible}
    members: dict[Cell, list[Net]] = collections.defaultdict(list)
    # conflict weight: number of existing cells incompatible with the signal
    weight = {s: sum(1 for c in eligible if cones[s] & cell_cones[c]) for s in signals}
    conflicts = {c: sum(1 for s in signals if cones[s] & cell_cones[c]) for c in eligible}
    used_once: set[Cell] = set()
    new = 0
    out: dict[Net, Cell] = {}
    for s in sorted(signals, key=lambda s: -weight[s]):
        cs = cones[s]
        cand = []
        for c, bc in bins.items():
            if bc & cs and method != "ovl":
                continue
            if method == "lx" and c in used_once:
                continue
            if method in ("wcm", "ovl") and len(members[c]) >= q:
                continue
            cand.append(c)
        if cand:
            if method == "lx":
                pick = max(cand, key=lambda c: conflicts.get(c, -1))
            else:
                # prefer bins that already hold members (pack cliques), then most-conflicted cells
                pick = max(cand, key=lambda c: (len(members[c]), conflicts.get(c, -1)))
        else:
            pick = f"__wc{new}"
            new += 1
            bins[pick] = 0
        out[s] = pick
        members[pick].append(s)
        bins[pick] |= cs
        used_once.add(pick)
    reused = sum(1 for c in members if not c.startswith("__wc"))
    return out, new, reused


def build_netlist(D: "Die | SparseDie", ctl: dict[Net, Cell], obs: dict[Net, Cell]) -> tuple[str, int]:
    """Pre-bond netlist text of die D, and the number of faults the added XOR/BUFF gates carry.
    ctl: inbound signal -> PPI name or new cell; obs: outbound signal -> PPO name or new cell.
    Control: an inbound net is renamed to its cell (existing scan input, or new input __ci<k>).
    Observation: nets on a new cell are XORed (or buffered, if alone) into a new output __co<k>; nets
    on an existing scan output o are XORed with o into __x_<o>, which replaces o as the output.
    Inbound nets missing from ctl keep their name; the caller declares them as free inputs."""
    lines: list[str] = []
    ins, outs = list(D.pis), list(D.pos)
    rename: dict[Net, Net] = {}
    for s, c in ctl.items():
        if c.startswith("__wc"):
            name = "__ci" + c[4:]
            if name not in ins:
                ins.append(name)
            rename[s] = name
        else:
            rename[s] = c
    for g in D.order:
        typ, a = D.gates[g]
        if typ in ("VDD", "GND"):
            lines.append(f"{g} = {typ.lower()}")
        else:
            lines.append(f"{g} = {typ}({', '.join(rename.get(i, i) for i in a)})")
    groups: dict[Cell, list[Net]] = collections.defaultdict(list)  # cell -> nets it observes
    for s, c in obs.items():
        groups[c].append(s)
    po_replace: dict[Net, Net] = {}
    xor_faults = 0
    for c, sig in groups.items():
        if c.startswith("__wc"):
            o = "__co" + c[4:]
            if len(sig) == 1:
                lines.append(f"{o} = BUFF({sig[0]})")
                xor_faults += 4
            else:
                lines.append(f"{o} = XOR({', '.join(sig)})")
                xor_faults += 2 * len(sig) + 2
            outs.append(o)
        else:
            o = f"__x_{c}"
            lines.append(f"{o} = XOR({', '.join([c] + sig)})")
            xor_faults += 2 * (len(sig) + 1) + 2
            po_replace[c] = o
    outs = [po_replace.get(o, o) for o in outs]
    text = "".join(f"INPUT({i})\n" for i in ins) + "".join(
        f"OUTPUT({o})\n" for o in dict.fromkeys(outs)) + "\n".join(lines) + "\n"
    return text, xor_faults


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("bench")
    ap.add_argument("--part", default="cluster:256",
                    help="cluster:S (BFS clusters, random die) or file:PATH (one die id per gate line)")
    ap.add_argument("--methods", default="full,lx,wcm")
    ap.add_argument("--q", type=int, default=4, help="wcm: max signals per cell")
    ap.add_argument("--p", type=float, default=1.0, help="wcm: fraction of existing cells eligible")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--workdir", default="work_reuse")
    ap.add_argument("--no-atpg", action="store_true")
    ap.add_argument("--write-hgr")
    a = ap.parse_args()
    inputs, outputs, gates = parse_bench(a.bench)
    if a.write_hgr:
        write_hgr(a.write_hgr, inputs, gates)
        print(f"wrote {a.write_hgr}")
        return
    rng = random.Random(a.seed)
    kind, arg = a.part.split(":", 1)
    die = cluster_partition(inputs, gates, int(arg), rng) if kind == "cluster" else read_partition(arg, gates, inputs)
    cut = {i for g, (_, ins) in gates.items() for i in ins if die.get(i) != die[g]}
    D = Die(inputs, outputs, gates, die, 0)
    t0 = time.time()
    fo = D.fanout_cones(D.cut_in + D.pis)
    fi = D.fanin_cones(D.cut_out + D.pos)
    tcone = time.time() - t0
    name = os.path.basename(a.bench).split(".")[0]
    os.makedirs(a.workdir, exist_ok=True)
    base: int | None = None
    for m in a.methods.split(","):
        t0 = time.time()
        if re.fullmatch(r"wcm\d+", m):
            a.q = int(m[3:])
            m_alg = "wcm"
        else:
            m_alg = m
        if m == "full":
            ctl = {s: f"__wc{k}" for k, s in enumerate(D.cut_in)}
            obs = {s: f"__wc{k}" for k, s in enumerate(D.cut_out)}
            nc, ro, nco, rc = len(D.cut_in), 0, len(D.cut_out), 0
        else:
            ctl, nc, rc = assign(D.cut_in, fo, D.pis, fo, m_alg, a.q, a.p, random.Random(a.seed))
            obs, nco, ro = assign(D.cut_out, fi, D.pos, fi, m_alg, a.q, a.p, random.Random(a.seed + 1))
        talg = time.time() - t0
        text, xf = build_netlist(D, ctl, obs)
        rec = dict(bench=name, part=a.part, method=m, q=a.q if m_alg == "wcm" else None,
                   p=a.p if m_alg == "wcm" else None, gates=len(gates), cut_nets=len(cut),
                   cut_ratio=round(len(cut) / len(gates), 4), die_gates=len(D.gates),
                   die_ppi=len(D.pis), die_ppo=len(D.pos), cut_in=len(D.cut_in), cut_out=len(D.cut_out),
                   new_ctl_cells=nc, new_obs_cells=nco, new_cells=nc + nco,
                   reused_ctl=rc, reused_obs=ro,
                   cells_saved_vs_full=round(1 - (nc + nco) / max(1, len(D.cut_in) + len(D.cut_out)), 4),
                   t_cones=round(tcone, 2), t_alg=round(talg, 2))
        if not a.no_atpg:
            p = os.path.join(a.workdir, f"{name}_{kind}{os.path.basename(arg)}_{m}.bench")
            open(p, "w").write(text)
            det, tot, pats = run_quaigh(p, 7200)
            if m == "full":
                base = tot - xf
            rec.update(detected=det, faults=tot, patterns=pats, added_xor_faults=xf,
                       cov_lower_bound=round(100 * (det - xf) / base, 2) if base else None)
        print(json.dumps(rec), flush=True)


if __name__ == "__main__":
    main()
