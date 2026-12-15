"""rp2.mag: two 2T read-port taps (8T-SRAM style) sharing a ground contact, sky130_fd_sc_hd row (2.72 um).
Bit a: RBLa - M2a(gate RWLa) - M1a(gate NETa) - GND; bit b mirrored. All nfet W/L 0.42/0.15 in the p-well half.
Units 5 nm (magscale 1 2). usage: gen_rp2.py OUT.mag WIDTH"""
import sys
out, W = sys.argv[1], int(sys.argv[2])
L = {k: [] for k in ["nwell", "pwell", "nmos", "ndiff", "ndiffc", "poly", "polycont", "locali", "viali", "metal1"]}
def r(l, x1, y1, x2, y2): L[l].append((x1, y1, x2, y2))
labels = []
r("nwell", -38, 261, W + 38, 582); r("pwell", 4, 21, W - 4, 157)
r("locali", 0, 527, W, 561); r("locali", 0, -17, W, 17)
r("metal1", 0, 496, W, 592); r("metal1", 0, -48, W, 48)
for x in range(29, W - 30, 92):
    r("viali", x, 527, x + 34, 561); r("viali", x, -17, x + 34, 17)
Y1, Y2 = 47, 131; cy = 89
x = 27
segs = []  # (kind, x1, x2): 'c' contact region, 'g' gate
# contact(8+34+11) gate(30) gap(42) gate(30) contact(11+34+11) gate gap gate contact(11+34+8)
def contact(x, l, rgt): return x + l + 34 + rgt
xa = x
# gate-to-gate gap 54 (not the 42 minimum) so a 54-wide contact pad clears the neighbouring gate line
c_rbla = (xa + 8, xa + 42); g_rwla = (xa + 53, xa + 83); g_neta = (xa + 137, xa + 167)
c_gnd = (xa + 178, xa + 212); g_netb = (xa + 223, xa + 253); g_rwlb = (xa + 307, xa + 337)
c_rblb = (xa + 348, xa + 382); xe = xa + 390
assert xe + 27 <= W, (xe, W)
r("ndiff", xa, Y1, xe, Y2)
for g_ in (g_rwla, g_neta, g_netb, g_rwlb):
    r("nmos", g_[0], Y1, g_[1], Y2)
for c in (c_rbla, c_gnd, c_rblb):
    r("ndiffc", c[0], cy - 17, c[1], cy + 17)
# gate poly up to staggered contact pads; li for pads
pads = {"NETa": (g_neta, 200), "NETb": (g_netb, 310), "RWLa": (g_rwla, 370), "RWLb": (g_rwlb, 440)}
for name, ((g1, g2), py) in pads.items():
    r("poly", g1, 21, g2, Y1); r("poly", g1, Y2, g2, py + 33)
    cx = (g1 + g2) // 2
    r("poly", cx - 27, py - 33, cx + 27, py + 33); r("polycont", cx - 17, py - 17, cx + 17, py + 17)
    r("locali", cx - 17, py - 33, cx + 17, py + 33)
    labels.append((cx - 17, py - 17, cx + 17, py + 17, name, "input"))
# RBL contacts: li up to pins; GND contact: li down to rail
for name, (c1, c2) in (("RBLa", c_rbla), ("RBLb", c_rblb)):
    r("locali", c1, cy - 33, c2, cy + 33)
    labels.append((c1, cy - 17, c2, cy + 17, name, "output"))
r("locali", c_gnd[0], -17, c_gnd[1], cy + 33)
with open(out, "w") as f:
    f.write("magic\ntech sky130A\nmagscale 1 2\ntimestamp 0\n")
    for l, rs in L.items():
        if rs:
            f.write(f"<< {l} >>\n" + "".join(f"rect {a} {b} {c} {d}\n" for a, b, c, d in rs))
    f.write("<< labels >>\n")
    for k, (a, b, c, d, n, io) in enumerate(labels, 1):
        f.write(f"flabel locali s {a} {b} {c} {d} 0 FreeSans 200 0 0 0 {n}\nport {k} nsew signal {io}\n")
    f.write("flabel metal1 s 29 527 63 561 0 FreeSans 200 0 0 0 VPWR\nport 20 nsew power bidirectional abutment\n")
    f.write("flabel metal1 s 29 -17 63 17 0 FreeSans 200 0 0 0 VGND\nport 21 nsew ground bidirectional abutment\n")
    f.write("flabel nwell s 29 527 63 561 0 FreeSans 200 0 0 0 VPB\nport 22 nsew power bidirectional\n")
    f.write("flabel pwell s 29 -17 63 17 0 FreeSans 200 0 0 0 VNB\nport 23 nsew ground bidirectional\n")
    f.write(f"<< properties >>\nstring FIXED_BBOX 0 0 {W} 544\n<< end >>\n")
