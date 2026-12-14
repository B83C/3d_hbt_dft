"""Write tg4.mag: a 4-bit transmission-gate injector cell for sky130_fd_sc_hd (row 2.72 um, site 0.46 um).
Units: magscale 1 2, so 1 unit = 5 nm. Bit i: nfet and pfet W/L 0.42/0.15 between IN<i> and OUT<i>;
all nfet gates on poly strip EN, all pfet gates on poly strip ENB. usage: gen_tg4.py OUT.mag X0 PITCH WIDTH"""
import sys
out, X0, P, W = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
L = {k: [] for k in ["nwell","pwell","nmos","pmos","ndiff","pdiff","ndiffc","pdiffc","poly","polycont","locali","viali","metal1"]}
def r(l, x1, y1, x2, y2): L[l].append((x1, y1, x2, y2))
labels = []
H = 544
r("nwell", -38, 261, W+38, 582); r("pwell", 4, 21, W-4, 157)
# rails (as in the library cells)
r("locali", 0, 527, W, 561); r("locali", 0, -17, W, 17)
r("metal1", 0, 496, W, 592); r("metal1", 0, -48, W, 48)
for x in range(29, W-30, 92):
    r("viali", x, 527, x+34, 561); r("viali", x, -17, x+34, 17)
NY = (47, 131); PY = (413, 497)
EN = (150, 180); ENB = (300, 330)
for i in range(4):
    x0 = X0 + i*P
    g = (x0+53, x0+83)
    for dl, cl, dev, (y1, y2) in (("ndiff","ndiffc","nmos",NY), ("pdiff","pdiffc","pmos",PY)):
        r(dl, x0, y1, g[0], y2); r(dev, g[0], y1, g[1], y2); r(dl, g[1], y1, x0+136, y2)
        cy = (y1+y2)//2
        r(cl, x0+8, cy-17, x0+42, cy+17); r(cl, x0+94, cy-17, x0+128, cy+17)
    r("poly", g[0], 21, g[1], NY[0]); r("poly", g[0], NY[1], g[1], EN[1])
    r("poly", g[0], ENB[0], g[1], PY[0]); r("poly", g[0], PY[1], g[1], 523)
    # IN column (left contacts) and OUT column (right contacts) on li1, rail to rail
    r("locali", x0+8, 56, x0+42, 488); r("locali", x0+94, 56, x0+128, 488)
    labels.append((x0+8, 289, x0+42, 323, f"IN{i}", "input")); labels.append((x0+94, 221, x0+128, 255, f"OUT{i}", "output"))
# poly strips and their contacts at the left edge
last = X0 + 3*P + 83
r("poly", 21, EN[0], last, EN[1]); r("poly", 21, ENB[0], last, ENB[1])
for c in (192, 315):  # EN, ENB contact centres; EN sits above its strip, 0.19 um clear of the ndiff
    # licon 34x34 on poly: poly encloses by 0.05 in x, 0.08 in y; li by 0.08 in y
    r("poly", 21, c-33, 75, c+33); r("polycont", 31, c-17, 65, c+17); r("locali", 31, c-33, 65, c+33)
labels.append((31, 175, 65, 209, "EN", "input")); labels.append((31, 298, 65, 332, "ENB", "input"))
with open(out, "w") as f:
    f.write("magic\ntech sky130A\nmagscale 1 2\ntimestamp 0\n")
    for l, rs in L.items():
        if rs:
            f.write(f"<< {l} >>\n" + "".join(f"rect {a} {b} {c} {d}\n" for a, b, c, d in rs))
    f.write("<< labels >>\n")
    for k, (a, b, c, d, n, io) in enumerate(labels, 1):
        f.write(f"flabel locali s {a} {b} {c} {d} 0 FreeSans 200 0 0 0 {n}\nport {k} nsew signal {io}\n")
    f.write(f"flabel metal1 s 29 527 63 561 0 FreeSans 200 0 0 0 VPWR\nport 20 nsew power bidirectional abutment\n")
    f.write(f"flabel metal1 s 29 -17 63 17 0 FreeSans 200 0 0 0 VGND\nport 21 nsew ground bidirectional abutment\n")
    f.write(f"flabel nwell s 29 527 63 561 0 FreeSans 200 0 0 0 VPB\nport 22 nsew power bidirectional\n")
    f.write(f"flabel pwell s 29 -17 63 17 0 FreeSans 200 0 0 0 VNB\nport 23 nsew ground bidirectional\n")
    f.write(f"<< properties >>\nstring FIXED_BBOX 0 0 {W} {H}\n<< end >>\n")
