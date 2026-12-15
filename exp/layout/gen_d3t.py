"""d3t.mag: one 3T dynamic control bit (sky130_fd_sc_hd row): access NMOS WBL -(WWL)- S, inverter S -> OUT.
OUT drives a TG injector's data input. Units 5 nm. usage: gen_d3t.py OUT.mag WIDTH"""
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
NY = (47, 131); PY = (413, 497)
# access transistor: WBL | WWL | S
a0 = 27
r("ndiff", a0, NY[0], a0 + 136, NY[1]); r("nmos", a0 + 53, NY[0], a0 + 83, NY[1])
c_wbl = (a0 + 8, a0 + 42); c_s = (a0 + 94, a0 + 128)
for c in (c_wbl, c_s): r("ndiffc", c[0], 72, c[1], 106)
# inverter: nmos GND | S | OUT, pmos VDD | S | OUT, after a diffusion break of 54
i0 = a0 + 136 + 54
g_s = (i0 + 53, i0 + 83)
r("ndiff", i0, NY[0], i0 + 136, NY[1]); r("nmos", g_s[0], NY[0], g_s[1], NY[1])
r("pdiff", i0, PY[0], i0 + 136, PY[1]); r("pmos", g_s[0], PY[0], g_s[1], PY[1])
c_gnd = (i0 + 8, i0 + 42); c_out = (i0 + 94, i0 + 128)
r("ndiffc", c_gnd[0], 72, c_gnd[1], 106); r("ndiffc", c_out[0], 72, c_out[1], 106)
r("pdiffc", c_gnd[0], 438, c_gnd[1], 472); r("pdiffc", c_out[0], 438, c_out[1], 472)
# S poly: one vertical line through both strips, plus a stub left to a contact pad between the strips
r("poly", g_s[0], 21, g_s[1], 523)
py = 250
r("poly", i0 - 20, py - 33, g_s[1], py + 33)          # stub + pad region (pad left of the GND column)
r("polycont", i0 - 10, py - 17, i0 + 24, py + 17)
# WWL poly: up to its pad
r("poly", a0 + 53, 21, a0 + 83, NY[0]); r("poly", a0 + 53, NY[1], a0 + 83, 360)
r("poly", a0 + 41, 330, a0 + 95, 396); r("polycont", a0 + 51, 346, a0 + 85, 380)
r("locali", a0 + 51, 330, a0 + 85, 396)
labels.append((a0 + 51, 346, a0 + 85, 380, "WWL", "input"))
# li: WBL pin at its contact; S from its contact up and right to the S pad; GND down, VDD up; OUT column
r("locali", c_wbl[0], 56, c_wbl[1], 122); labels.append((c_wbl[0], 72, c_wbl[1], 106, "WBL", "inout"))
r("locali", c_s[0], 56, c_s[1], py + 17); r("locali", c_s[0], py - 17, i0 + 40, py + 17)
r("locali", c_gnd[0], -17, c_gnd[1], 122); r("locali", c_gnd[0], 422, c_gnd[1], 561)
r("locali", c_out[0], 56, c_out[1], 488); labels.append((c_out[0], 221, c_out[1], 255, "OUT", "output"))
with open(out, "w") as f:
    f.write("magic\ntech sky130A\nmagscale 1 2\ntimestamp 0\n")
    for l, rs in L.items():
        if rs: f.write(f"<< {l} >>\n" + "".join(f"rect {a} {b} {c} {d}\n" for a, b, c, d in rs))
    f.write("<< labels >>\n")
    for k, (a, b, c, d, n, io) in enumerate(labels, 1):
        f.write(f"flabel locali s {a} {b} {c} {d} 0 FreeSans 200 0 0 0 {n}\nport {k} nsew signal {io}\n")
    for n, l_, k in (("VPWR", "metal1", 20), ("VGND", "metal1", 21)):
        y = 527 if n == "VPWR" else -17
        f.write(f"flabel {l_} s 29 {y} 63 {y + 34} 0 FreeSans 200 0 0 0 {n}\nport {k} nsew {'power' if n == 'VPWR' else 'ground'} bidirectional abutment\n")
    f.write("flabel nwell s 29 527 63 561 0 FreeSans 200 0 0 0 VPB\nport 22 nsew power bidirectional\n")
    f.write("flabel pwell s 29 -17 63 17 0 FreeSans 200 0 0 0 VNB\nport 23 nsew ground bidirectional\n")
    f.write(f"<< properties >>\nstring FIXED_BBOX 0 0 {W} 544\n<< end >>\n")
