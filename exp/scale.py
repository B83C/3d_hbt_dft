#!/usr/bin/env python3
"""Pre-bond coverage at multi-million-gate scale.

Differences from partial_exp.py / reuse_exp.py, all needed past a few hundred thousand gates:

- SparseDie: logic cones are BFS'd on demand and kept as Python sets of gate indices; the
  quadratic per-gate bitsets of reuse_exp.Die are never built. Cones larger than --cone-cap
  are treated as incompatible with everything (conservative: such a signal gets its own cell).
- Sampled assignment: each signal tries --cand random open cells and takes the first one whose
  cone is disjoint from its own (the exact disjoint-cone rule is kept).
- Split ATPG: the die netlist is cut into output groups; each group's fan-in cone is written once
  as a sub-netlist; groups run in parallel through the Quaigh fork.
- Sampled grading: a uniform random sample of --faults original faults (stems on die gates and
  die inputs, branches on fanout pins) is fault-simulated by fsim.py in each group that contains
  it, with uncontrolled inputs at X. Coverage is reported with a 95 % confidence interval.

Observation (which outbound nets get a tap), in the order main() applies it:
- --obs-select structural: SparseDie.select_observed drops taps no fault needs as its last path to an
  observation point (rule 1, no coverage cost).
- --ff-chain: outbound nets driven directly by a scan flip-flop Q get no tap; the chain (flush) test
  observes them, and their stem faults are credited after grading (rule 2, mux-D scan cell assumed).
- --tap-budget F: SparseDie.budget_drop drops the taps protecting the fewest private nodes, up to F of
  the observed nodes (rule 3, spends coverage slack; grading measures the real loss).
--sample-atpg makes Quaigh target only the sampled faults (much faster on big dies; the coverage
estimate is unchanged because grading is done here either way).

Pipeline of main():
  1. parse the full bench and the partition, build the SparseDie of the chosen die;
  2. assign inbound nets to control cells (existing scan inputs or new injectors) and pick and assign
     the observed outbound nets to observation cells (existing scan outputs or new XOR taps);
  3. write the pre-bond die netlist and draw the fault sample;
  4. cut the netlist into output groups, write each group's fan-in cone as a sub-netlist;
  5. run Quaigh ATPG and fsim grading per group in parallel (run_group), merge the detected faults;
  6. print one JSON line with the cell counts, coverage and where the missed faults sit.
"""
import argparse, collections, json, math, multiprocessing, os, random, re, subprocess, sys, time
from collections.abc import Callable, Iterable
from typing import NamedTuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prebond_exp import parse_bench  # noqa: E402
from reuse_exp import build_netlist, read_partition  # noqa: E402
from fsim import FaultSim, read_patterns  # noqa: E402
from nltypes import Cone, DieId, Fault, Gates, Net, Partition, Witness  # noqa: E402

Cell = str
"""A scan cell (existing die input or output) or a new wrapper cell, named __wc<k>."""
ConeFn = Callable[[Net, int], "Cone | None"]
"""(net, cap) -> cone positions, or None if the cone has more than cap gates."""


class GroupJob(NamedTuple):
    """Work for one output group, sent to a worker process (run_group)."""
    gi: int                  # group index
    sub_path: str            # sub-netlist file (g<gi>.bench)
    free: set[Net]           # inputs with no injector: X in ATPG and grading
    faults: list[Fault]      # sampled faults inside this group's cone
    limit: int | None        # Quaigh SAT conflict limit per fault
    targeted: bool           # --sample-atpg: ATPG on the sampled faults only


class GroupResult(NamedTuple):
    """What run_group returns."""
    det: set[Fault]          # sampled faults the group's patterns detect
    gates: int               # gates in the sub-netlist
    patterns: int            # patterns Quaigh kept
    aborted: int             # faults Quaigh gave up on at the conflict limit


class Budget(NamedTuple):
    """What SparseDie.budget_drop returns."""
    kept: list[Net]          # taps still kept
    dropped: int             # taps dropped
    lost: int                # private nodes given up (no observation point left)
    observed: int            # nodes that reach some observation point, before the drop


class SparseDie:
    """One die of a split full-scan netlist, without per-gate bitsets (scales to millions of gates).

    Attributes:
      gates    gate name -> (type, input nets), only gates placed on this die
      pis      die inputs: chip inputs, scan flip-flop Q and SRAM read data (pseudo inputs) on this die
      pos      die outputs: chip outputs and scan flip-flop D nets (pseudo outputs) of this die's flip-flops
      cut_in   inbound nets: used on this die, driven on the other (need control pre-bond)
      cut_out  outbound nets: driven on this die, used on the other (candidates for observation)
      order    gates in topological order; idx maps a gate to its position (cones are sets of positions)
      users    net -> gates on this die that read it
    """

    def __init__(self, inputs: list[Net], outputs: list[Net], gates: Gates, die: Partition, d: DieId):
        # die: net or gate -> die id (reuse_exp.read_partition), plus "__outdie__" for pseudo outputs
        self.gates: Gates = {g: v for g, v in gates.items() if die[g] == d}
        self.pis: list[Net] = [i for i in inputs if die.get(i) == d]
        pis_set = set(self.pis)  # membership tests below: a list here made the constructor quadratic
        self.cut_in = sorted({i for g in self.gates for i in self.gates[g][1] if die.get(i) != d})
        off: set[Net] = set()  # this die's nets read on the other die
        for g, (_, ins) in gates.items():
            if die[g] != d:
                off.update(i for i in ins if die.get(i) == d)
        po_set = set(outputs)
        outdie: dict[Net, DieId] = die.get("__outdie__", {})
        self.pos: list[Net] = [o for o in outputs if outdie.get(o, die.get(o)) == d
                    and (o in self.gates or o in pis_set)]
        # Flip-flop data inputs on this die driven from the other die. No die gate reads them, so they
        # are not inbound nets for stuck-at (scan loads the state directly), but pre-bond they float, so
        # at-speed capture needs an injector on each (tf_loc.py --ffd-inject). Counted for area.
        self.ffd_in: list[Net] = [o for o in outputs if outdie.get(o, die.get(o)) == d
                                  and o not in self.gates and o not in pis_set]
        cross_po = {o for o in outputs if o in self.gates and outdie.get(o, d) != d}
        # Outbound nets: driven on this die (by a gate or by a die input such as a flip-flop Q or a
        # chip input) and used on the other. Nets driven by die inputs were left out before 2026-12-03,
        # which left their faults unobserved and undercounted the cross-die signals.
        self.cut_out: list[Net] = sorted({n for n in off if (n in self.gates or n in pis_set) and n not in po_set} | cross_po)
        self.order: list[Net] = self._topo()
        self.idx: dict[Net, int] = {g: k for k, g in enumerate(self.order)}
        self.users: dict[Net, list[Net]] = collections.defaultdict(list)
        for g in self.order:
            for i in self.gates[g][1]:
                self.users[i].append(g)

    def _topo(self) -> list[Net]:
        """Kahn's algorithm over this die's gates; nets from the other die or die inputs count as sources."""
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

    def fanout_cone(self, src: Net, cap: int) -> Cone | None:
        """Positions of the die gates reachable forward from net src, or None if more than cap gates.
        Used for control sharing: two inbound nets may share an injector only if these cones are disjoint."""
        seen: Cone = set()
        stack = list(self.users.get(src, ()))
        while stack:
            g = stack.pop()
            k = self.idx[g]
            if k in seen:
                continue
            seen.add(k)
            if len(seen) > cap:
                return None
            stack.extend(self.users.get(g, ()))
        return seen

    def select_observed(self, chain: frozenset[Net] = frozenset()) -> list[Net]:
        """Rule 1: keep a tap only on the sink-most outbound nets, those with no observation point
        downstream on this die. Observation points are scan outputs and every outbound net (a dropped
        tap's net still reaches a kept one further down). Outbound nets in `chain` (scan flip-flop
        outputs, observed by the chain test) count as observation points and are never returned.

        Why this is enough: every node upstream of a dropped tap s reaches s, s reaches some outbound net
        or scan output below it, and following that chain down ends at a kept tap or a scan output. So
        every fault keeps a path to an observation point. Why it is minimal: a sink-most tap is the only
        observation point its own net reaches, so it cannot go. The kept set is therefore unique, and
        one pass in reverse topological order finds it (O(gates + pins)). Whether ATPG can still use
        the remaining paths is checked by grading.

        Gives the same set as the earlier greedy with two witnesses per node (git b3824f6), which
        dropped a tap only when every node in its fan-in reached another observation point."""
        obs = set(self.pos) | set(self.cut_out)  # chain nets are outbound nets, so included
        below: set[Net] = set()  # gates with an observation point strictly downstream

        def reaches(n: Net) -> bool:
            return any(u in obs or u in below for u in self.users.get(n, ()))

        for g in reversed(self.order):
            if reaches(g):
                below.add(g)
        pos = set(self.pos)
        return [s for s in self.cut_out if s not in chain and (s in pos or not reaches(s))]

    def private_counts(self, kept: Iterable[Net], chain: frozenset[Net] = frozenset()) -> tuple[dict[Net, int], int]:
        """For each kept tap, the number of nodes (gates and die inputs) for which it is the only reachable
        observation point (scan outputs, kept taps and chain-observed outputs count). Also returns the number
        of nodes that reach any observation point. Two witnesses per node: a node with two survives losing either."""
        obs = set(self.pos) | set(kept) | set(chain)
        pis = set(self.pis)
        pusers: dict[Net, list[Net]] = collections.defaultdict(list)
        for g in self.order:
            for i in self.gates[g][1]:
                if i in pis:
                    pusers[i].append(g)
        users: Callable[[Net], Iterable[Net]] = lambda n: self.users.get(n, ()) if n in self.gates else pusers.get(n, ())
        W: dict[Net, Witness] = {}

        def witness(n: Net) -> Witness:
            w = [n] if n in obs else []
            for u in users(n):
                for x in W[u]:
                    if x not in w:
                        w.append(x)
                        if len(w) == 2:
                            return tuple(w)
            return tuple(w)

        for g in reversed(self.order):
            W[g] = witness(g)
        for i in self.pis:
            W[i] = witness(i)
        kept_set = set(kept)
        priv = collections.Counter(w[0] for w in W.values() if len(w) == 1 and w[0] in kept_set)
        return {t: priv.get(t, 0) for t in kept_set}, sum(1 for w in W.values() if w)

    def budget_drop(self, kept: list[Net], chain: frozenset[Net], frac: float) -> Budget:
        """Spend coverage slack: drop the kept taps that protect the fewest private nodes, while the private
        nodes given up stay within frac of all observed nodes. A structural estimate; grading measures it.
        Returns (taps still kept, taps dropped, private nodes given up, observed nodes)."""
        pc, nobs = self.private_counts(kept, chain)
        lost = 0
        drop: set[Net] = set()
        for t in sorted(kept, key=lambda t: (pc[t], t)):
            if lost + pc[t] > frac * nobs:
                break
            lost += pc[t]
            drop.add(t)
        return Budget([t for t in kept if t not in drop], len(drop), lost, nobs)

    def noderank(self, kept: list[Net], chain: frozenset[Net]) -> dict[Net, float]:
        """NodeRank score of each kept tap (Chaudhuri, Banerjee, Chakrabarty, ATS 2020), as a baseline
        ranking for rule 3. Every gate and die input injects one unit of error; error flows forward,
        split over the fan-out branches in proportion to the probability that the branch's gate
        propagates it (side inputs non-controlling, signal probabilities from a topological pass with
        die inputs at 0.5, inputs independent). An observation point (scan output, chain net, kept tap)
        absorbs all error reaching it; a net with no fan-out and no observation point loses it.
        Returns the error absorbed at each kept tap."""
        obs = set(self.pos) | set(chain) | set(kept)
        p1: dict[Net, float] = {}  # probability that a net is 1

        def prob(n: Net) -> float:
            return p1.get(n, 0.5)  # die inputs and nets from the other die

        for g in self.order:
            t, ins = self.gates[g]
            v = [prob(i) for i in ins]
            if t in ("AND", "NAND"):
                q = math.prod(v)
            elif t in ("OR", "NOR"):
                q = 1 - math.prod(1 - x for x in v)
            elif t in ("XOR", "XNOR"):
                q = 0.0
                for x in v:
                    q = q * (1 - x) + (1 - q) * x
            elif t in ("NOT", "BUFF"):
                q = v[0]
            else:  # VDD / GND
                q = 1.0 if t == "VDD" else 0.0
            p1[g] = 1 - q if t in ("NAND", "NOR", "XNOR", "NOT") else q

        def sens(g: Net, k: int) -> float:
            """Probability that gate g passes a change on its input pin k."""
            t, ins = self.gates[g]
            others = [prob(i) for j, i in enumerate(ins) if j != k]
            if t in ("AND", "NAND"):
                return math.prod(others)
            if t in ("OR", "NOR"):
                return math.prod(1 - x for x in others)
            return 1.0

        err: dict[Net, float] = collections.defaultdict(float)
        score: dict[Net, float] = collections.defaultdict(float)

        def push(n: Net) -> None:
            e = err[n] + 1.0
            if n in obs:
                score[n] += e
                return
            branches = [(u, k) for u in self.users.get(n, ()) for k, i in enumerate(self.gates[u][1]) if i == n]
            w = [sens(u, k) for u, k in branches]
            tot = sum(w)
            if not branches:
                return
            if tot == 0:
                w, tot = [1.0] * len(branches), float(len(branches))
            for (u, _), x in zip(branches, w):
                err[u] += e * x / tot

        for i in self.pis:  # die inputs come before every gate
            push(i)
        for g in self.order:
            push(g)
        return {t: score.get(t, 0.0) for t in kept}

    def fanin_cone(self, sink: Net, cap: int) -> Cone | None:
        """Positions of the die gates in the fan-in of net sink, or None if more than cap gates.
        Used for observation sharing: two outbound nets may share an XOR tap only if these cones are disjoint."""
        seen: Cone = set()
        stack = [sink] if sink in self.gates else []
        while stack:
            g = stack.pop()
            k = self.idx[g]
            if k in seen:
                continue
            seen.add(k)
            if len(seen) > cap:
                return None
            stack.extend(i for i in self.gates[g][1] if i in self.gates)
        return seen


def assign_sparse(signals: list[Net], sig_cone: ConeFn, cells: list[Cell], cell_cone: ConeFn, q: int, cand: int,
                  cap: int, rng: random.Random, loc: dict[str, tuple[int, int]] | None = None,
                  dmax: float = math.inf) -> tuple[dict[Net, Cell], int, int]:
    """Disjoint-cone sharing with sampled candidates. Returns (assignment, new cells, cells used).

    signals    nets to assign (inbound for control, outbound for observation)
    sig_cone   cone function for a signal (SparseDie.fanout_cone or fanin_cone)
    cells      existing scan cells that may be reused (die inputs or die outputs)
    cell_cone  cone function for an existing cell
    q          at most q signals per cell
    cand       random open cells tried per signal before a new cell is made
    cap        cone size limit; a signal or cell with a larger cone shares with nothing
    Signals go largest cone first. Each cell's cone grows as signals join it, so every pair of signals
    on one cell has disjoint cones (the rule of Agrawal and Chakrabarty). New cells are named __wc<k>.
    loc, dmax  locality (sharing only within reach of the wiring): with a finite dmax, a signal may join a cell
               only if the cell's anchor is within Manhattan distance dmax of the signal's location (loc, same
               units). An existing cell's anchor is its own location (cells without one are not shared); a new
               cell's anchor is its first signal. Candidates come from a grid of dmax-sized buckets."""
    local = loc is not None and dmax != math.inf
    grid: dict[tuple[int, int], list[Cell]] = collections.defaultdict(list)
    anchor: dict[Cell, tuple[int, int]] = {}
    G = max(1, int(dmax)) if local else 1

    def gkey(p: tuple[int, int]) -> tuple[int, int]:
        return (p[0] // G, p[1] // G)

    if local:
        assert loc is not None
        for c in cells:
            if c in loc:
                anchor[c] = loc[c]
                grid[gkey(loc[c])].append(c)
    cones = {s: sig_cone(s, cap) for s in signals}
    def size(s: Net) -> int:
        c = cones[s]
        return len(c) if c is not None else 10 ** 9  # uncapped cones count as largest

    order = sorted(signals, key=lambda s: -size(s))
    bins: dict[Cell, Cone] = {}  # cell -> union of the cones of its signals (and its own)
    members: collections.Counter[Cell] = collections.Counter()
    open_bins = list(cells) if not local else []
    rng.shuffle(open_bins)
    closed: set[Cell] = set()    # full or unusable; removed from open_bins lazily
    unusable: set[Cell] = set()  # cone over cap: shares with nothing
    out: dict[Net, Cell] = {}
    new = 0
    for s in order:
        cs = cones[s]
        pick: Cell | None = None
        if cs is not None and local:
            assert loc is not None
            p = loc.get(s)
            near: list[Cell] = []
            if p is not None:
                kx, ky = gkey(p)
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        for b in grid.get((kx + dx, ky + dy), ()):
                            a = anchor[b]
                            if b not in closed and b not in unusable and abs(a[0] - p[0]) + abs(a[1] - p[1]) <= dmax:
                                near.append(b)
            for b in rng.sample(near, min(cand, len(near))):
                if b not in bins:
                    c = cell_cone(b, cap) if not b.startswith("__wc") else set()
                    if c is None:
                        unusable.add(b)
                        closed.add(b)
                        continue
                    bins[b] = c
                if cs.isdisjoint(bins[b]):
                    pick = b
                    break
        elif cs is not None and open_bins:
            if len(closed) > len(open_bins) // 2:  # compact lazily removed bins
                open_bins = [b for b in open_bins if b not in closed]
                closed = set()
            tries = rng.sample(range(len(open_bins)), min(cand, len(open_bins)))
            for t in tries:
                b = open_bins[t]
                if b in closed or b in unusable:
                    continue
                if b not in bins:
                    c = cell_cone(b, cap) if not b.startswith("__wc") else set()
                    if c is None:
                        unusable.add(b)
                        closed.add(b)
                        continue
                    bins[b] = c
                if cs.isdisjoint(bins[b]):
                    pick = b
                    break
        if pick is None:
            pick = f"__wc{new}"
            new += 1
            bins[pick] = set()
            if local:
                assert loc is not None
                if s in loc:
                    anchor[pick] = loc[s]
                    grid[gkey(loc[s])].append(pick)
            else:
                open_bins.append(pick)
        out[s] = pick
        members[pick] += 1
        if cs is not None:
            bins[pick] |= cs
        else:
            unusable.add(pick)  # an uncapped cone keeps its cell to itself
        if members[pick] >= q or pick in unusable:
            closed.add(pick)
    used = len(set(out.values()))
    return out, new, used


def net_locations(D: "SparseDie", xy_path: str, ioxy_path: str, gate_order: list[Net]) -> dict[str, tuple[int, int]]:
    """Placement location (DEF units) of every net and scan cell a die's sharing can use: a gate's output net
    at its cell, a flip-flop or SRAM pin (.ioxy) at its cell, an inbound net at its first sink on this die
    (where its injector would sit). Chip pins have no location."""
    loc: dict[str, tuple[int, int]] = {}
    for g_, l in zip(gate_order, open(xy_path)):
        x, y = l.split()
        loc[g_] = (int(x), int(y))
    for l in open(ioxy_path):
        k, n, x, y = l.split()
        loc.setdefault(n, (int(x), int(y)))
    for s in D.cut_in:
        for u in D.users.get(s, ()):
            if u in loc:
                loc[s] = loc[u]
                break
    return loc


def run_group(job: GroupJob) -> GroupResult:
    """ATPG and grading for one output group (runs in a worker process).
    job = (group index, sub-netlist path, floating inputs, sampled faults in this group, Quaigh conflict
    limit, targeted). Runs Quaigh on the sub-netlist, grades the faults with fsim on its patterns, and
    caches the result in <sub>.res.json so an interrupted run resumes. Returns (detected faults, gates,
    patterns, faults Quaigh aborted)."""
    gi, sub_path, free, faults, limit, targeted = job
    res = sub_path + ".res.json"
    if os.path.exists(res):  # finished in an earlier, interrupted run with the same arguments
        try:
            d = json.load(open(res))
            return GroupResult({tuple(f) for f in d["det"]}, d["gates"], d["patterns"], d.get("aborted", 0))
        except (ValueError, KeyError):
            os.remove(res)  # empty or cut short by a machine crash: run the group again
    t0 = time.time()
    cmd = ["quaigh", "atpg", sub_path, "-o", sub_path + ".test"] + (["--conflict-limit", str(limit)] if limit else [])
    if targeted:  # ATPG on the sampled faults only; grading below is unchanged
        with open(sub_path + ".faults", "w") as fl:
            fl.write("".join(" ".join(map(str, f)) + "\n" for f in faults))
        cmd += ["--faults-file", sub_path + ".faults"]
        # Inputs with no injector float pre-bond: grading below treats them as X, so ATPG must too,
        # or a fault's only targeted pattern may rely on a value they cannot be given
        xin = sorted(free)
        if xin:
            with open(sub_path + ".xin", "w") as fl:
                fl.write("".join(i + "\n" for i in xin))
            cmd += ["--x-inputs", sub_path + ".xin"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"quaigh failed on group {gi} ({r.returncode}): {r.stderr[-600:]}")
    m = re.search(r"Aborted at the conflict limit[^:]*: (\d+)", r.stdout)
    aborted = int(m.group(1)) if m else 0
    # grade: stems with detects, branches (gate, pin, value) with detects_branch
    si, so, sg = parse_bench(sub_path)
    pats = read_patterns(sub_path + ".test", len(si))
    fs = FaultSim(si, so, sg)
    fs.good(pats, [i for i in si if i in free])
    det: set[Fault] = set()
    for f in faults:
        if len(f) == 2:
            if fs.detects(f[0], f[1]):
                det.add(f)
        elif fs.detects_branch(f[0], f[1], f[2]):
            det.add(f)
    with open(res + ".tmp", "w") as f:
        json.dump(dict(det=sorted(det, key=str), gates=len(sg), patterns=len(pats), aborted=aborted,
                       t=round(time.time() - t0, 1)), f)
        f.flush()
        os.fsync(f.fileno())  # the data must be on disk before the rename, or a crash can leave an empty file
    os.replace(res + ".tmp", res)
    return GroupResult(det, len(sg), len(pats), aborted)


def cone_of_outputs(gates: Gates, outs: Iterable[Net]) -> set[Net]:
    """Gate names in the transitive fan-in of the nets outs (the logic an output group needs)."""
    seen: set[Net] = set()
    stack = list(outs)
    while stack:
        n = stack.pop()
        if n in seen or n not in gates:
            continue
        seen.add(n)
        stack.extend(gates[n][1])
    return seen


def main() -> None:
    """Run one die; see the module docstring for the steps. Prints one JSON line."""
    ap = argparse.ArgumentParser()
    ap.add_argument("bench")
    ap.add_argument("--part", required=True, help="file:PATH.die (with optional .iodie)")
    ap.add_argument("--die", type=int, default=0)
    ap.add_argument("--q", type=int, default=16)
    ap.add_argument("--cand", type=int, default=16)
    ap.add_argument("--cone-cap", type=int, default=5000)
    ap.add_argument("--obs-frac", type=float, default=1.0, help="observe this fraction, largest cone first")
    ap.add_argument("--obs-select", choices=["all", "structural"], default="all",
                    help="structural: observe only the outbound signals some fault needs as its last path "
                         "to an observation point (SparseDie.select_observed); overrides --obs-frac")
    ap.add_argument("--groups", type=int, default=16)
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--faults", type=int, default=100000)
    ap.add_argument("--full-wrapper", action="store_true",
                    help="dedicated control and observation cell on every cross-die signal (baseline)")
    ap.add_argument("--faults-file", help="grade this sample (a sample.json from another run of the same die)")
    ap.add_argument("--conflict-limit", type=int, help="Quaigh gives up on a fault after this many SAT conflicts; "
                    "such faults count as missed unless another pattern detects them")
    ap.add_argument("--ff-chain", action="store_true",
                    help="no tap on outbound nets driven directly by a scan flip-flop Q: the chain test observes "
                         "them (mux-D scan cell assumed). Needs <part>.iodie and <part>.macroin")
    ap.add_argument("--tap-budget", type=float, default=0.0,
                    help="structural: also drop the taps protecting the fewest private nodes, up to this fraction "
                         "of observed nodes (spends coverage slack; grading measures the real loss)")
    ap.add_argument("--tap-drop", type=int, help="baseline: instead of --tap-budget, drop this many kept taps, "
                    "lowest score first by --tap-rank")
    ap.add_argument("--tap-rank", choices=["private", "noderank"], default="noderank",
                    help="score for --tap-drop: private node count (as rule 3) or NodeRank error flow")
    ap.add_argument("--ctl-own", action="store_true",
                    help="every inbound net gets its own control cell (no sharing), e.g. one control-matrix bit each; "
                         "observation as selected by --obs-select")
    ap.add_argument("--share-dist", type=float, default=math.inf,
                    help="locality: a net shares a cell only with nets within this Manhattan distance (um) of the "
                         "cell's anchor; needs <part>.xy, .ioxy and the bench in their gate order (DEF units: 2000/um)")
    ap.add_argument("--share-ff-only", action="store_true",
                    help="inbound nets share only flip-flop scan cells (launch at capture, for at-speed test), never "
                         "chip inputs or SRAM read data. Needs <part>.iodie and <part>.macroin")
    ap.add_argument("--sample-atpg", action="store_true",
                    help="Quaigh targets only the sampled faults (quaigh atpg --faults-file): same coverage "
                         "estimate, much faster, but patterns_total no longer counts a complete test set")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--workdir", default="work_scale")
    a = ap.parse_args()
    os.makedirs(a.workdir, exist_ok=True)
    T: dict[str, float] = {}  # wall time per step
    # 1. netlist, partition and die
    t0 = time.time()
    inputs, outputs, gates = parse_bench(a.bench)
    gate_order = list(gates)
    die = read_partition(a.part.split(":", 1)[1], gates, inputs)
    T["parse"] = time.time() - t0
    t0 = time.time()
    D = SparseDie(inputs, outputs, gates, die, a.die)
    del gates, die
    T["die"] = time.time() - t0
    t0 = time.time()
    # 2a. control: each inbound net gets an existing scan input or a new injector
    rng = random.Random(a.seed)
    loc: dict[str, tuple[int, int]] | None = None
    dmax = math.inf
    if a.share_dist != math.inf:  # sharing only within reach of the wiring
        base_l = a.part.split(":", 1)[1].rsplit(".die", 1)[0]
        loc = net_locations(D, base_l + ".xy", base_l + ".ioxy", gate_order)
        dmax = a.share_dist * 2000
    if a.full_wrapper or a.ctl_own:  # every inbound net its own control cell (full wrapper, or a control-matrix bit)
        ctl = {s: f"__wc{k}" for k, s in enumerate(D.cut_in)}
        nc = cu = len(ctl)
    else:
        srcs = D.pis
        if a.share_ff_only:  # inbound nets share only flip-flop scan cells, which launch at capture
            base_ = a.part.split(":", 1)[1].rsplit(".die", 1)[0]
            ffq_ = {l.split()[1] for l in open(base_ + ".iodie") if l.startswith("I ")}
            ffq_ -= {l.strip() for l in open(base_ + ".macroin")}
            srcs = [p for p in D.pis if p in ffq_]
        ctl, nc, cu = assign_sparse(D.cut_in, D.fanout_cone, srcs, D.fanout_cone, a.q, a.cand, a.cone_cap, rng, loc, dmax)
    # 2b. which outbound nets to observe (rules 2, 1, 3 below; or the older --obs-frac)
    outs: list[Net] = D.cut_out
    chain: frozenset[Net] = frozenset()
    if a.ff_chain:
        base = a.part.split(":", 1)[1].rsplit(".die", 1)[0]
        ffq = {l.split()[1] for l in open(base + ".iodie") if l.startswith("I ")}
        ffq -= {l.strip() for l in open(base + ".macroin")}  # SRAM read data is not a scan cell
        chain = frozenset(x for x in D.cut_out if x in ffq)
        outs = [x for x in outs if x not in chain]
    budget: dict[str, float | str] | None = None
    if a.obs_select == "structural":
        outs = D.select_observed(chain)
        if a.tap_drop is not None:  # baseline: drop a fixed number of taps by the chosen ranking
            sc = D.noderank(outs, chain) if a.tap_rank == "noderank" else {t: float(c) for t, c in D.private_counts(outs, chain)[0].items()}
            drop = set(sorted(outs, key=lambda t: (sc[t], t))[: a.tap_drop])
            outs = [t for t in outs if t not in drop]
            budget = dict(rank=a.tap_rank, taps_dropped=len(drop))
        elif a.tap_budget:
            outs, nd, lost, nobs = D.budget_drop(outs, chain, a.tap_budget)
            budget = dict(frac=a.tap_budget, taps_dropped=nd, private_nodes_lost=lost, observed_nodes=nobs)
    elif a.obs_frac < 1.0:
        fanin_size = {s: len(D.fanin_cone(s, a.cone_cap) or ()) for s in outs}
        outs = sorted(outs, key=lambda s: -fanin_size[s])[: round(a.obs_frac * len(outs))]
    # 2c. observation: each observed net is XORed into an existing scan output or a new tap cell
    if a.full_wrapper:
        obs = {s: f"__wc{k}" for k, s in enumerate(outs)}
        no = ou = len(obs)
    else:
        obs, no, ou = assign_sparse(outs, D.fanin_cone, D.pos, D.fanin_cone, a.q, a.cand, a.cone_cap, rng, loc, dmax)
    T["assign"] = time.time() - t0
    # 3. pre-bond die netlist (inbound nets with no cell stay as free inputs) and fault sample
    t0 = time.time()
    text, _ = build_netlist(D, ctl, obs)
    free = set(s for s in D.cut_in if s not in ctl)
    full = os.path.join(a.workdir, "die_full.bench")
    open(full, "w").write("".join(f"INPUT({s})\n" for s in sorted(free)) + text)
    ii, oo, gg = parse_bench(full)
    # fault universe: stems on original die gates and die inputs, branches on fanout pins of original gates
    fanout = collections.Counter(i for _, ins in gg.values() for i in ins)
    stems = [g for g in D.gates if D.gates[g][0] not in ("VDD", "GND")] + list(D.pis)
    branch_pins = [(g, k) for g in D.gates for k, i in enumerate(gg[g][1]) if fanout[i] > 1]
    total = 2 * len(stems) + 2 * len(branch_pins)
    n = min(a.faults, total)
    sample: list[Fault] = []
    for x in rng.sample(range(total), n):
        if x < 2 * len(stems):
            sample.append((stems[x // 2], x % 2))
        else:
            y = x - 2 * len(stems)
            g, k = branch_pins[y // 2]
            sample.append((g, k, y % 2))
    if a.faults_file:
        sample = [tuple(f) for f in json.load(open(a.faults_file))]
        n = len(sample)
    with open(os.path.join(a.workdir, "sample.json"), "w") as f:
        json.dump(sample, f)
    # 4. output groups and their sub-netlists
    in_group: set[Fault] = set()  # sampled faults that sit in at least one group (others reach no output)
    # neighbouring outputs share logic: contiguous groups overlap far less than shuffled ones
    o = list(oo)
    sized_jobs: list[tuple[int, GroupJob]] = []  # (gates in the group's cone, job)
    in_pos = {x: k for k, x in enumerate(ii)}  # input order, so each group's inputs keep the file order
    by_site: dict[Net, list[int]] = collections.defaultdict(list)  # fault site -> positions in the sample
    for k, f in enumerate(sample):
        by_site[f[0]].append(k)
    size = math.ceil(len(o) / a.groups)
    for gi in range(a.groups):
        grp = o[gi * size:(gi + 1) * size]
        if not grp:
            continue
        cg = cone_of_outputs(gg, grp)
        used = {i for g in cg for i in gg[g][1] if i not in gg} | {x for x in grp if x not in gg}
        sub_in = sorted((i for i in used if i in in_pos), key=in_pos.__getitem__)
        sp = os.path.join(a.workdir, f"g{gi}.bench")
        with open(sp, "w") as f:
            f.write("".join(f"INPUT({i})\n" for i in sub_in))
            f.write("".join(f"OUTPUT({x})\n" for x in grp))
            for g in sorted(cg):  # fixed order: set order changes with Python's per-run string hashing
                t, ins = gg[g]
                f.write(f"{g} = {t.lower()}\n" if t in ("VDD", "GND") else f"{g} = {t}({', '.join(ins)})\n")
        inset = set(sub_in)
        mine = [sample[k] for k in sorted({k for x in (cg | inset) for k in by_site.get(x, ())})]
        in_group.update(mine)
        sized_jobs.append((len(cg), GroupJob(gi, sp, free & inset, mine, a.conflict_limit, a.sample_atpg)))
    del gg
    # largest groups first, so that no big group starts last and runs alone at the end
    jobs = [j for _, j in sorted(sized_jobs, key=lambda x: -x[0])]
    T["split"] = time.time() - t0
    # 5. ATPG and grading per group; a fault counts as detected if any group's patterns detect it
    t0 = time.time()
    detected: set[Fault] = set()
    sizes: list[int] = []
    npat = nab = 0
    # Fresh worker processes: forked ones slowly copy the parent's whole die as Python's garbage
    # collector touches it, which multiplies memory by the number of jobs.
    with multiprocessing.get_context("spawn").Pool(a.jobs) as pool:
        for det, size, p, ab in pool.imap_unordered(run_group, jobs):
            nab += ab
            detected |= det
            sizes.append(size)
            npat += p
    T["atpg_grade"] = time.time() - t0
    # --ff-chain: a stuck-at on a scan flip-flop's Q net is caught by the chain test (mux-D scan cell,
    # scan path leaving from the functional Q pin), so these stem faults need no tap
    credited = {f for f in sample if len(f) == 2 and f[0] in chain and f not in detected}
    detected |= credited
    # 6. report: where the undetected sample sits, coverage with a 95 % binomial confidence interval
    und = [f for f in sample if f not in detected]
    with open(os.path.join(a.workdir, "undetected.json"), "w") as f:
        json.dump(und, f)
    pis = set(D.pis)
    why = collections.Counter("no path to any output" if f not in in_group else
                              ("branch" if len(f) == 3 else "die input stem" if f[0] in pis else "gate stem")
                              for f in und)
    kinds = collections.Counter(D.gates[f[0]][0] for f in und if f[0] in D.gates)
    internal = sum(1 for f in und if f[0].startswith("_g"))
    p = len(detected) / n
    ci = 1.96 * math.sqrt(p * (1 - p) / n)
    print(json.dumps(dict(bench=os.path.basename(a.bench), part=a.part, die=a.die, die_gates=len(D.gates),
                          cut_in=len(D.cut_in), cut_out=len(D.cut_out), scan_in=len(D.pis), scan_out=len(D.pos),
                          observed=len(outs), q=a.q, new_cells=nc + no, ctl_cells=cu, obs_cells=ou,
                          faults_total=total, faults_sampled=n, groups=a.groups, group_gates_max=max(sizes),
                          group_gates_sum=sum(sizes), patterns_total=npat, cov=round(100 * p, 2), ci95=round(100 * ci, 2),
                          full_wrapper=a.full_wrapper, ctl_own=a.ctl_own, obs_select=a.obs_select, conflict_limit=a.conflict_limit, sample_atpg=a.sample_atpg, ff_chain=a.ff_chain, tap_budget=budget, chain_nets=len(chain), ffd_inbound=len(D.ffd_in), share_ff_only=a.share_ff_only, share_dist=(None if a.share_dist == math.inf else a.share_dist), chain_credited=len(credited), atpg_aborted=nab, undetected=len(und), undetected_where=dict(why),
                          undetected_gate_types=dict(kinds.most_common(6)), undetected_inside_cells=internal,
                          t={k: round(v, 1) for k, v in T.items()})), flush=True)


if __name__ == "__main__":
    main()
