"""s6t.mag: one static 6T control bit (SRAM-style, sky130_fd_sc_hd row). NMOS diffusion:
WBL | WLa | Q | pd(gate QB) | GND | pd(gate Q) | QB | WLb | WBLB; PMOS: Q | pu(QB) | VDD | pu(Q) | QB.
Q drives a TG injector's data input. Q/QB cross-coupled on li; QB's nmos-to-pmos link on metal1. Units 5 nm."""
import sys
out, W = sys.argv[1], int(sys.argv[2])
L = {k: [] for k in ["nwell", "pwell", "nmos", "pmos", "ndiff", "pdiff", "ndiffc", "pdiffc", "poly", "polycont", "locali", "viali", "metal1"]}
def r(l, x1, y1, x2, y2): L[l].append((x1, y1, x2, y2))
labels = []
r("nwell", -38, 261, W + 38, 582); r("pwell", 4, 21, W - 4, 157)
r("locali", 0, 527, W, 561); r("locali", 0, -17, W, 17)
r("metal1", 0, 496, W, 592); r("metal1", 0, -48, W, 48)
for x in range(29, W - 30, 92):
    r("viali", x, 527, x + 34, 561); r("viali", x, -17, x + 34, 17)
a = 27
c = lambda o: (a + o, a + o + 34)          # contact x
g = lambda o: (a + o, a + o + 30)          # gate x
c1, g1, c2, g2, c3, g3, c4, g4, c5 = c(8), g(53), c(94), g(139), c(180), g(225), c(266), g(311), c(352)
NY, PY = (47, 131), (413, 497)
r("ndiff", a, NY[0], a + 394, NY[1])
for gg in (g1, g2, g3, g4): r("nmos", gg[0], NY[0], gg[1], NY[1])
for cc in (c1, c2, c3, c4, c5): r("ndiffc", cc[0], 72, cc[1], 106)
r("pdiff", c2[0] - 8, PY[0], c4[1] + 8, PY[1])
for gg in (g2, g3): r("pmos", gg[0], PY[0], gg[1], PY[1])
for cc in (c2, c3, c4): r("pdiffc", cc[0], 438, cc[1], 472)
# poly: QB (g2) and Q (g3) lines through both strips; WL lines (g1, g4) up to their pads
for gg in (g2, g3): r("poly", gg[0], 21, gg[1], 523)
for gg in (g1, g4): r("poly", gg[0], 21, gg[1], NY[0])
def pad(gg, y, name=None):
    cx = (gg[0] + gg[1]) // 2
    r("poly", cx - 27, y - 33, cx + 27, y + 33); r("polycont", cx - 17, y - 17, cx + 17, y + 17)
    if name:
        r("locali", cx - 17, y - 33, cx + 17, y + 33); labels.append((cx - 17, y - 17, cx + 17, y + 17, name, "input"))
    return cx
# WLa: line up, then a stub left to a pad clear of the Q column
r("poly", g1[0], NY[1], g1[1], 233); r("poly", 23, 167, g1[1], 233)
r("polycont", 33, 183, 67, 217); r("locali", 33, 167, 67, 233); labels.append((33, 183, 67, 217, "WLa", "input"))
# WLb: line up, then a stub right to a pad clear of the Q pad and the QB column
r("poly", g4[0], NY[1], g4[1], 263); r("poly", g4[0], 197, 417, 263)
r("polycont", 373, 213, 407, 247); r("locali", 373, 197, 407, 263); labels.append((373, 213, 407, 247, "WLb", "input"))
qx = pad(g3, 200); qbx = pad(g2, 320)
# Q: li column c2 (nmos to pmos) + horizontal to the Q pad
r("locali", c2[0], 56, c2[1], 217); r("locali", c2[0], 183, qx + 33, 217)   # Q: nmos contact up to the Q pad level
r("locali", c2[0], 422, c2[1], 488)                                          # Q: pmos contact pad
r("viali", c2[0], 183, c2[1], 217); r("viali", c2[0], 422, c2[1], 456)
r("metal1", c2[0] - 6, 171, c2[1] + 6, 468)                                  # Q: nmos-to-pmos link on metal1
# QB: li from the pmos contact down to the QB pad level and left to the QB pad; nmos contact joined on metal1
r("locali", c4[0], 303, c4[1], 488); r("locali", qbx - 17, 303, c4[1], 337); r("locali", qbx - 17, 287, qbx + 17, 353)
r("locali", c4[0], 56, c4[1], 140); r("viali", c4[0], 100, c4[1], 134); r("viali", c4[0], 303, c4[1], 337)
r("metal1", c4[0] - 6, 88, c4[1] + 6, 349)
# GND / VDD, bitlines
r("locali", c3[0], -17, c3[1], 122); r("locali", c3[0], 422, c3[1], 561)
r("locali", c1[0], 56, c1[1], 122); labels.append((c1[0], 72, c1[1], 106, "WBL", "inout"))
r("locali", c5[0], 56, c5[1], 122); labels.append((c5[0], 72, c5[1], 106, "WBLB", "inout"))
labels.append((c2[0], 56, c2[1], 90, "Q", "output"))
with open(out, "w") as f:
    f.write("magic\ntech sky130A\nmagscale 1 2\ntimestamp 0\n")
    for l, rs in L.items():
        if rs: f.write(f"<< {l} >>\n" + "".join(f"rect {x1} {y1} {x2} {y2}\n" for x1, y1, x2, y2 in rs))
    f.write("<< labels >>\n")
    for k, (x1, y1, x2, y2, n, io) in enumerate(labels, 1):
        f.write(f"flabel locali s {x1} {y1} {x2} {y2} 0 FreeSans 200 0 0 0 {n}\nport {k} nsew signal {io}\n")
    f.write("flabel metal1 s 29 527 63 561 0 FreeSans 200 0 0 0 VPWR\nport 20 nsew power bidirectional abutment\n")
    f.write("flabel metal1 s 29 -17 63 17 0 FreeSans 200 0 0 0 VGND\nport 21 nsew ground bidirectional abutment\n")
    f.write("flabel nwell s 29 527 63 561 0 FreeSans 200 0 0 0 VPB\nport 22 nsew power bidirectional\n")
    f.write("flabel pwell s 29 -17 63 17 0 FreeSans 200 0 0 0 VNB\nport 23 nsew ground bidirectional\n")
    f.write(f"<< properties >>\nstring FIXED_BBOX 0 0 {W} 544\n<< end >>\n")
