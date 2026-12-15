#!/usr/bin/env python3
"""Cost of matrix (2T read-port) observation against XOR-tree taps, 24 dies, structural.

Per die, cross-die signals pooled by signal over all dies, sky130 GE:
  xor     0.75 x inbound (TG) + 2.3 x taps (xor2_1 leaf) + 7 x dedicated control and observation cells
  matrix  0.75 x inbound + TAP x taps (drawn 2T cell, per tap) + periphery + 7 x dedicated control cells
          (observation needs no scan cells: taps are read through the matrix)
  periphery: C columns x COL GE (precharge + keeper + sense inverter + MISR bit) + R rows x ROW GE (row shift
  register bit + row-line buffer), R x C >= taps, R <= RMAX (cells per bitline, from SPICE), C chosen to minimise.
Configurations: the per-die budget (taps at each die's F, coverage >= 97.5 %) and the full rule 1 + 2 set (F = 0,
coverage of the flip-flop-rule runs). Test time: R row reads per pattern vs scan shift length (flops / chains).
Wiring: R row lines across the die width, C column lines across its height, and tracks used.
usage: matrix_cost.py [TAP_GE] [COL_GE] [ROW_GE] [RMAX]
"""
import json, math, sys
TAP = float(sys.argv[1]) if len(sys.argv) > 1 else 0.83
COL = float(sys.argv[2]) if len(sys.argv) > 2 else 11.0
ROW = float(sys.argv[3]) if len(sys.argv) > 3 else 7.0
RMAX = int(sys.argv[4]) if len(sys.argv) > 4 else 128
DBU = 2000
area = {l.split()[0]: (int(l.split()[1]) / DBU, int(l.split()[2]) / DBU) for l in open("die_area.txt")}
B = {(l.split()[0], int(l.split()[1])): l.split()[2] for l in open("tf_budget.txt")}
tag = {"0": "ffc", "0.005": "tb005", "0.01": "tb01", "0.02": "tb02"}
rel = {}
for l in open("ceil_res/tb_vs_ceiling.jsonl"):
    r = json.loads(l); rel[r["die"]] = r["rel"]
TA = {(r["design"], r["die"]): r for r in map(json.loads, open("tf_res/o3d/tf_area.jsonl"))}

def last(path): return json.loads(open(path).readlines()[-1])

def periph(T):
    if T == 0: return 0.0, 0, 0
    best = None
    for C in range(max(1, math.ceil(T / RMAX)), T + 1):
        R = math.ceil(T / C)
        cost = COL * C + ROW * R
        if best is None or cost < best[0]: best = (cost, R, C)
        if C > 4 * math.sqrt(T) + RMAX: break
    return best

tot = {k: 0.0 for k in ("sig", "xor_b", "mat_b", "mat_f", "per_b", "per_f")}
rows = []
for (n, d), F in sorted(B.items()):
    j = last(f"scale_res/{tag[F]}_{n}_d{d}.jsonl"); jf = last(f"scale_res/ffc_{n}_d{d}.jsonl")
    a = TA[(n, d)]
    S = a["outbound"]; inb = a["inbound"]; ctl_new = a["new_cells_any"]; obs_new = max(0, j["new_cells"] - ctl_new)
    Tb = a["taps_rule2"]; Tf = jf["observed"]
    xor_b = 0.75 * inb + 2.3 * Tb + 7 * (ctl_new + obs_new)
    pb, Rb, Cb = periph(Tb); pf, Rf, Cf = periph(Tf)
    mat_b = 0.75 * inb + TAP * Tb + pb + 7 * ctl_new
    mat_f = 0.75 * inb + TAP * Tf + pf + 7 * ctl_new
    flops = j.get("scan_in") or 0
    w, h = area[n]
    rows.append(dict(die=f"{n} d{d}", S=S, Tb=Tb, Tf=Tf, Rb=Rb, Cb=Cb, Rf=Rf, Cf=Cf, xor_b=xor_b / S, mat_b=mat_b / S, mat_f=mat_f / S,
                     per_b=pb / S, cov_b=rel.get(f"{tag[F]}_{n}_d{d}"), cov_f=rel.get(f"ffc_{n}_d{d}"), flops=flops,
                     wire_mm=(Rf * w + Cf * h) / 1000, track_pct=100 * max(Rf / (h / 0.46), Cf / (w / 0.46))))
    for k, v in (("sig", S), ("xor_b", xor_b), ("mat_b", mat_b), ("mat_f", mat_f), ("per_b", pb), ("per_f", pf)):
        tot[k] += v
print(f"TAP {TAP} GE, column {COL} GE, row {ROW} GE, max {RMAX} cells per bitline")
print(f"{'die':26s} {'signals':>7s} {'taps b/full':>12s} {'grid full RxC':>14s} | {'XOR b':>6s} {'mat b':>6s} {'mat full':>8s} GE/sig | {'cov b':>6s} {'cov full':>8s} | rows/pattern vs flops | wire mm, tracks %")
for r in rows:
    print(f"{r['die']:26s} {r['S']:7d} {r['Tb']:5d}/{r['Tf']:<6d} {r['Rf']:5d}x{r['Cf']:<6d} | {r['xor_b']:6.2f} {r['mat_b']:6.2f} {r['mat_f']:8.2f}        | {str(r['cov_b']):>6s} {str(r['cov_f']):>8s} | {r['Rf']:4d} vs {r['flops']:6d} | {r['wire_mm']:6.1f}, {r['track_pct']:.1f}")
S = tot["sig"]
print(f"pooled GE per signal: XOR at budget {tot['xor_b']/S:.3f}; matrix at budget {tot['mat_b']/S:.3f} (periphery {tot['per_b']/S:.3f}); "
      f"matrix full rule 1+2 {tot['mat_f']/S:.3f} (periphery {tot['per_f']/S:.3f})")
