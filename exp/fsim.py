#!/usr/bin/env python3
"""Three-valued (0/1/X), bit-parallel stuck-at fault simulator for .bench netlists.

Each net holds two bitmasks over the pattern set: `one` (bit set where the net is 1) and
`zero` (bit set where it is 0). A bit clear in both is X. A fault is detected by a pattern
when some primary output has a known good value and the opposite known faulty value.

Used to grade pre-bond patterns honestly:
  - inputs listed in `x_inputs` stay X in every pattern (floating cross-die inputs);
  - only the fault sites the caller lists are counted (original die gates and inputs),
    so added DFT gates never inflate coverage.
"""
import collections
import heapq
from collections.abc import Iterable, Sequence

from nltypes import Fault, Gates, GateType, Mask, Net, StuckAt, Val


def _eval(typ: GateType, ins: Sequence[Val]) -> Val:
    """Evaluate one gate on bit-parallel three-valued inputs: ins is a list of (one, zero) masks.
    Returns the output's (one, zero). Inverting gates swap the two masks."""
    if typ in ("AND", "NAND"):
        o, z = -1, 0
        for a1, a0 in ins:
            o &= a1
            z |= a0
        return (z, o) if typ == "NAND" else (o, z)
    if typ in ("OR", "NOR"):
        o, z = 0, -1
        for a1, a0 in ins:
            o |= a1
            z &= a0
        return (z, o) if typ == "NOR" else (o, z)
    if typ == "NOT":
        a1, a0 = ins[0]
        return a0, a1
    if typ in ("BUFF", "BUF"):
        return ins[0]
    if typ in ("XOR", "XNOR"):
        o, z = ins[0]
        for b1, b0 in ins[1:]:
            o, z = (o & b0) | (z & b1), (o & b1) | (z & b0)
        return (z, o) if typ == "XNOR" else (o, z)
    raise ValueError(typ)


class FaultSim:
    """Fault simulator for one netlist (inputs, outputs, gates as returned by parse_bench).
    Call good() (or good_vals()) first to simulate the fault-free circuit on a pattern set; then
    detects() and detects_branch() return, per fault, the mask of patterns that detect it. Each fault
    is simulated event-driven: only gates whose value changes are re-evaluated, in topological order."""

    def __init__(self, inputs: list[Net], outputs: list[Net], gates: Gates):
        # topological order and fan-out lists, used by the event-driven fault propagation
        self.inputs, self.outputs, self.gates = inputs, outputs, gates
        self.consts = {g for g, (t, _) in gates.items() if t in ("VDD", "GND")}
        users: dict[Net, list[Net]] = collections.defaultdict(list)  # net -> gates reading it
        indeg: dict[Net, int] = {}
        for g, (t, ins) in gates.items():
            deps = [i for i in ins if i in gates]
            indeg[g] = len(deps)
            for i in ins:
                users[i].append(g)
        q = collections.deque(g for g, n in indeg.items() if n == 0)
        order: list[Net] = []
        while q:
            g = q.popleft()
            order.append(g)
            for u in users[g]:
                if u in indeg:
                    indeg[u] -= 1
                    if indeg[u] == 0:
                        q.append(u)
        assert len(order) == len(gates), "combinational loop"
        self.order = order
        self.topo: dict[Net, int] = {g: k for k, g in enumerate(order)}  # gate -> topological position
        self.users = users
        self.outset = set(outputs)
        # set by good() / good_vals(): good value of every net, all-patterns mask, pattern count
        self.val: dict[Net, Val] = {}
        self.full: Mask = 0
        self.P = 0

    def good(self, patterns: Sequence[str], x_inputs: Iterable[Net]) -> dict[Net, Val]:
        """Fault-free simulation. patterns: list of dicts or list of bit-strings in `self.inputs` order.
        Inputs in x_inputs are X in every pattern. Stores and returns net -> (one, zero)."""
        P = len(patterns)
        full = (1 << P) - 1
        val: dict[Net, Val] = {}
        xs = set(x_inputs)
        for k, name in enumerate(self.inputs):
            if name in xs:
                val[name] = (0, 0)
                continue
            one = 0
            for p, pat in enumerate(patterns):
                if pat[k] == "1":
                    one |= 1 << p
            val[name] = (one, full & ~one)
        for name in xs:
            val.setdefault(name, (0, 0))
        for g in self.order:
            t, ins = self.gates[g]
            if t == "VDD":
                val[g] = (full, 0)
            elif t == "GND":
                val[g] = (0, full)
            else:
                val[g] = _eval(t, [val[i] for i in ins])
        self.val, self.full, self.P = val, full, P
        return val

    def good_vals(self, inval: dict[Net, Val], P: int) -> dict[Net, Val]:
        """Good simulation from explicit input value pairs {name: (one, zero)}; missing = X."""
        full = (1 << P) - 1
        val = {name: inval.get(name, (0, 0)) for name in self.inputs}
        for g in self.order:
            t, ins = self.gates[g]
            if t == "VDD":
                val[g] = (full, 0)
            elif t == "GND":
                val[g] = (0, full)
            else:
                val[g] = _eval(t, [val[i] for i in ins])
        self.val, self.full, self.P = val, full, P
        return val

    def tf_coverage(self, patterns: Sequence[str], x_inputs: Iterable[Net], loc_map: dict[Net, Net | None],
                    sites: Iterable[Net], branch_gates: Iterable[Net] = ()) -> tuple[int, int]:
        """Launch-on-capture transition-fault coverage.

        V1 = `patterns` (scan-loaded). V2 inputs: each input in `loc_map` takes the V1 response
        of its mapped net (the flop's captured D value; X if the net is not in this netlist);
        other inputs hold their V1 value; `x_inputs` stay X. A slow-to-rise fault at a line is
        detected by a pair if the line is 0 in V1 and the V2 pattern detects stuck-at-0 there
        (slow-to-fall symmetric). Returns (detected, total)."""
        v1 = self.good(patterns, x_inputs)
        P = self.P
        init = {n: v for n, v in v1.items()}
        xs = set(x_inputs)
        inval: dict[Net, Val] = {}
        for name in self.inputs:
            if name in xs:
                continue
            if name in loc_map:
                src = loc_map[name]
                inval[name] = v1.get(src, (0, 0)) if src is not None else (0, 0)
            else:
                inval[name] = v1[name]
        self.good_vals(inval, P)
        det = tot = 0
        for s in sites:
            i1, i0 = init[s]
            for v, need in ((0, i0), (1, i1)):  # slow-to-rise needs 0 in V1, then s-a-0 test in V2
                tot += 1
                if need and (self.detects(s, v) & need):
                    det += 1
        for g in branch_gates:
            for k, i in enumerate(self.gates[g][1]):
                if len(self.users[i]) > 1:
                    i1, i0 = init[i]
                    for v, need in ((0, i0), (1, i1)):
                        tot += 1
                        if need and (self.detects_branch(g, k, v) & need):
                            det += 1
        return det, tot

    def detects(self, site: Net, stuck: StuckAt) -> Mask:
        """Return bitmask of patterns that detect `site` stuck-at `stuck`."""
        val, full = self.val, self.full
        fv = (full, 0) if stuck else (0, full)
        g1, g0 = val[site]
        # activation: good value known and opposite to the stuck value
        act = g0 if stuck else g1
        if not act:
            return 0
        faulty: dict[Net, Val] = {site: fv}  # nets whose value differs from the good one
        det = 0
        if site in self.outset:
            det |= act
        heap = [(self.topo[u], u) for u in set(self.users[site]) if u in self.topo]
        heapq.heapify(heap)
        seen = {u for _, u in heap}
        while heap:
            _, g = heapq.heappop(heap)
            t, ins = self.gates[g]
            nv = _eval(t, [faulty.get(i, val[i]) for i in ins])
            if nv == val[g]:
                continue
            faulty[g] = nv
            if g in self.outset:
                b1, b0 = val[g]
                det |= (b1 & nv[1]) | (b0 & nv[0])
            for u in self.users[g]:
                if u in self.topo and u not in seen:
                    seen.add(u)
                    heapq.heappush(heap, (self.topo[u], u))
        return det

    def _propagate(self, start: Net, faulty: dict[Net, Val]) -> Mask:
        """Propagate faulty values from gate `start` (already in `faulty`); return detect mask."""
        val = self.val
        det = 0
        if start in self.outset:
            b1, b0 = val[start]
            nv = faulty[start]
            det |= (b1 & nv[1]) | (b0 & nv[0])
        heap = [(self.topo[u], u) for u in set(self.users[start]) if u in self.topo]
        heapq.heapify(heap)
        seen = {u for _, u in heap}
        while heap:
            _, g = heapq.heappop(heap)
            t, ins = self.gates[g]
            nv = _eval(t, [faulty.get(i, val[i]) for i in ins])
            if nv == val[g]:
                continue
            faulty[g] = nv
            if g in self.outset:
                b1, b0 = val[g]
                det |= (b1 & nv[1]) | (b0 & nv[0])
            for u in self.users[g]:
                if u in self.topo and u not in seen:
                    seen.add(u)
                    heapq.heappush(heap, (self.topo[u], u))
        return det

    def detects_branch(self, gate: Net, idx: int, stuck: StuckAt) -> Mask:
        """Detect mask for input pin `idx` of `gate` stuck-at `stuck` (fanout branch fault)."""
        val, full = self.val, self.full
        t, ins = self.gates[gate]
        src = val[ins[idx]]
        act = src[0] if stuck == 0 else src[1]  # (one, zero): stuck-at-0 needs the source at 1
        if not act:
            return 0
        fv = (full, 0) if stuck else (0, full)
        nv = _eval(t, [fv if k == idx else val[i] for k, i in enumerate(ins)])
        if nv == val[gate]:
            return 0
        return self._propagate(gate, {gate: nv})

    def undetected(self, sites: Iterable[Net], branch_gates: Iterable[Net] = ()) -> list[Fault]:
        """Fault ids not detected: (site, v) stems and (gate, pin, v) branches, same set as coverage()."""
        und: list[Fault] = []
        for s in sites:
            for v in (0, 1):
                if not self.detects(s, v):
                    und.append((s, v))
        for g in branch_gates:
            for k, i in enumerate(self.gates[g][1]):
                if len(self.users[i]) > 1:
                    for v in (0, 1):
                        if not self.detects_branch(g, k, v):
                            und.append((g, k, v))
        return und

    def coverage(self, sites: Iterable[Net], branch_gates: Iterable[Net] = ()) -> tuple[int, int]:
        """Stem faults on `sites`, plus branch faults on input pins of `branch_gates` whose
        source net fans out to more than one gate (single-fanout branches equal the stem)."""
        det = tot = 0
        for s in sites:
            for v in (0, 1):
                tot += 1
                if self.detects(s, v):
                    det += 1
        for g in branch_gates:
            for k, i in enumerate(self.gates[g][1]):
                if len(self.users[i]) > 1:
                    for v in (0, 1):
                        tot += 1
                        if self.detects_branch(g, k, v):
                            det += 1
        return det, tot


def read_patterns(path: str, n_inputs: int) -> list[str]:
    """Read a Quaigh test file: one pattern per line as '<index>: <bits>', '*' lines are comments.
    Returns bit-strings in the netlist's input order."""
    pats = []
    for line in open(path):
        line = line.strip()
        if not line or line.startswith("*"):
            continue
        bits = line.split(":", 1)[1].strip()
        if len(bits) != n_inputs:
            raise ValueError(f"pattern width {len(bits)} != {n_inputs} inputs")
        pats.append(bits)
    return pats
