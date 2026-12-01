#!/usr/bin/env python3
"""Re-split a converted placement into two dies with a placement checkerboard.

Tiles of T x T DEF units alternate between die 0 and die 1, like folding the 2D layout. Smaller
tiles give more cross-die nets; locality is kept, unlike a random split. Writes <out>.die and
<out>.iodie for the same bench (gate order from the bench file), plus the resulting cross-die net
count. Use --target to search T for a cross-die-nets-per-cell ratio (cells, not the converter's
primitive gates: the problem's 5 M gates / 500 k signals is about 0.1 per cell).
"""
import argparse, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prebond_exp import parse_bench


def split(xy, ioxy, T):
    die = [((x // T) + (y // T)) % 2 for x, y in xy]
    io = {k: ((x // T) + (y // T)) % 2 for k, (x, y) in ioxy.items()}
    return die, io


def n_cells(gates, ioxy):
    """Library cells: one per combinational cell output net (converter gates not named _g*_)
    plus one per sequential cell or macro (distinct pseudo-input coordinates approximate them)."""
    # cell outputs are BUFF gates; the converter's QN = NOT(Q) gates belong to flip-flops
    comb = sum(1 for g, (typ, _) in gates.items() if typ == "BUFF" and not g.startswith("_g"))
    seq = len({xy for (k, n), xy in ioxy.items() if k == "I"})
    return comb + seq


def cut_ratio(gates, names, die, io, inputs, cells):
    d = dict(zip(names, die))
    for (k, n), v in io.items():
        if k == "I":
            d[n] = v
    cut = set()
    for g, (_, ins) in gates.items():
        for i in ins:
            if i in d and d[i] != d[g]:
                cut.add(i)
    return len(cut), len(cut) / cells


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("base", help="converted prefix, e.g. o3d_data/bp_quad")
    ap.add_argument("out")
    ap.add_argument("--tile", type=int)
    ap.add_argument("--target", type=float, help="search tile size for this cross-die nets per gate")
    a = ap.parse_args()
    inputs, outputs, gates = parse_bench(a.base + ".bench")
    names = list(gates)
    xy = [tuple(map(int, l.split())) for l in open(a.base + ".xy")]
    ioxy = {}
    for l in open(a.base + ".ioxy"):
        k, n, x, y = l.split()
        ioxy[(k, n)] = (int(x), int(y))
    cells = n_cells(gates, ioxy)
    if a.target:
        lo, hi = 50, 2_000_000
        for _ in range(22):
            T = (lo * hi) ** 0.5
            die, io = split(xy, ioxy, int(T))
            n, r = cut_ratio(gates, names, die, io, inputs, cells)
            print(f"tile {int(T)}: {n} cross-die nets, {r:.4f} per cell", flush=True)
            if abs(r - a.target) / a.target < 0.03:
                break
            if r > a.target:
                lo = T
            else:
                hi = T
        T = int(T)
    else:
        T = a.tile
    die, io = split(xy, ioxy, T)
    n, r = cut_ratio(gates, names, die, io, inputs, cells)
    open(a.out + ".die", "w").write("\n".join(map(str, die)) + "\n")
    open(a.out + ".iodie", "w").write("".join(f"{k} {nm} {v}\n" for (k, nm), v in io.items()))
    print(f"final tile {T}: {n} cross-die nets, {r:.4f} per cell; cells {cells}, bench gates {len(gates)}")


if __name__ == "__main__":
    main()
