#!/usr/bin/env python3
"""Matrix (2T read-port) observation of tapped nets, sky130 ngspice: replaces the XOR-tree tap.

Each tap is an 8T-SRAM-style read port: the tapped functional net drives only the gate of M1; M2 (gate = row
select RWL) connects M1 to the column bitline RBL. Read: precharge RBL high, raise one RWL; a tapped net at 1
discharges RBL, at 0 RBL stays high (held by a weak keeper against the leakage of the other cells in the column).
A sense inverter on RBL gives the column bit for a MISR or capture flip-flop.

Part 1 (func): delay added to a functional cross-die net by the M1 gate load, same net as injector.py
  (buf_2 driver, 5 fF pad, nand2_1 receiver), against no load and the TG injector.
Part 2 (column): N cells on one bitline with wire capacitance; precharge PMOS, keeper PMOS (gate = sense output),
  sense inverter (inv_1).
  read1  selected cell's net = 1: time from RWL rise to sense output rise.
  read0  selected net = 0, every other net = 1, their rows off (worst leakage): RBL and sense output after a
         hold window; a flip is a read error.
usage: matrix_read.py [N ...]   (prints one dict per case)
"""
import os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import injector  # noqa: E402

PDK = injector.PDK
NF = "sky130_fd_pr__nfet_01v8"
PF = "sky130_fd_pr__pfet_01v8"
G = "ad=0.1113 pd=1.37 as=0.1113 ps=1.37"  # junctions as in the drawn TG cell (min device)


def run(text):
    p = "/tmp/mread.sp"
    open(p, "w").write(text)
    r = subprocess.run(["ngspice", "-b", p], capture_output=True, text=True)
    return r.stdout + r.stderr


def num(pat, s):
    m = re.search(pat + r"\s*=\s*(-?[\d.]+e[-+]\d+|-?[\d.]+)", s)
    return float(m.group(1)) if m else None


def func_delay(corner):
    """Post-bond driver-to-receiver delay with the M1 gate on the net (M2 off, RBL precharged)."""
    out = {}
    for v in ("none", "rtap", "tg"):
        d = injector.deck(corner, "tg" if v == "tg" else "none", "post", 0)
        if v == "rtap":
            extra = ["Vrbl rbl 0 1.8", "Vrwl rwl 0 0",
                     f"Xm2 rbl rwl x 0 {NF} w=0.42 l=0.15 {G}", f"Xm1 x hb 0 0 {NF} w=0.42 l=0.15 {G}"]
            d = d.replace("Vb rb 0 1.8", "\n".join(extra) + "\nVb rb 0 1.8")
        o = run(d)
        tr, tf = num(r"\btr", o), num(r"\btf", o)
        out[v] = round(1e12 * (tr + tf) / 2, 1) if tr and tf else None
    return dict(corner=corner, tpd_none_ps=out["none"], tpd_rtap_ps=out["rtap"], tpd_tg_ps=out["tg"],
                added_rtap_ps=round(out["rtap"] - out["none"], 2), added_tg_ps=round(out["tg"] - out["none"], 2))


def column(corner, temp, n, case, wire_ff_per_um=0.2, length_um=500.0, keeper_l=1.0, hold_ns=50.0):
    L = [f"* column {n} {case} {corner}", f'.lib "{PDK}/libs.tech/ngspice/sky130.lib.spice" {corner}',
         f'.include "{PDK}/libs.ref/sky130_fd_sc_hd/spice/sky130_fd_sc_hd.spice"', f".temp {temp}",
         "Vdd VPWR 0 1.8",
         # precharge active-low 0..1 ns, then off
         "Vpre preb 0 PWL(0 0 1n 0 1.05n 1.8)",
         f"Cw rbl 0 {wire_ff_per_um * length_um}f",
         f"Xpc rbl preb VPWR VPWR {PF} w=1.0 l=0.15",
         f"Xkp rbl so VPWR VPWR {PF} w=0.42 l={keeper_l}",
         "Xsa rbl 0 0 VPWR VPWR so sky130_fd_sc_hd__inv_1"]
    for k in range(n):
        sel = k == 0
        net = (1 if case == "read1" else 0) if sel else 1
        L.append(f"Vn{k} n{k} 0 {1.8 * net}")
        L.append(f"Vw{k} w{k} 0 " + ("PWL(0 0 1.2n 0 1.25n 1.8)" if sel else "0"))
        L.append(f"Xa{k} rbl w{k} x{k} 0 {NF} w=0.42 l=0.15 {G}")
        L.append(f"Xb{k} x{k} n{k} 0 0 {NF} w=0.42 l=0.15 {G}")
    if case == "read1":
        L += [".tran 2p 6n", ".meas tran tread TRIG v(w0) VAL=0.9 RISE=1 TARG v(so) VAL=0.9 RISE=1",
              ".meas tran vrbl FIND v(rbl) AT=5.9n"]
    else:
        end = 1.25 + hold_ns
        L += [f".tran 20p {end}n", f".meas tran vrbl FIND v(rbl) AT={end - 0.01}n",
              f".meas tran vso FIND v(so) AT={end - 0.01}n", f".meas tran vmin MIN v(rbl) FROM=1.3n TO={end - 0.01}n"]
    L.append(".end")
    o = run("\n".join(L))
    if case == "read1":
        t = num(r"\btread", o)
        return dict(corner=corner, temp=temp, n=n, case=case, read_ps=round(1e12 * t, 1) if t else None,
                    rbl_end_v=num(r"\bvrbl", o))
    return dict(corner=corner, temp=temp, n=n, case=case, hold_ns=hold_ns, rbl_min_v=num(r"\bvmin", o),
                so_end_v=num(r"\bvso", o), error=(num(r"\bvso", o) or 0) > 0.9)


def main():
    ns = [int(x) for x in sys.argv[1:]] or [64, 128]
    for c in ("tt", "ss"):
        print(func_delay(c), flush=True)
    for c, t in (("tt", 27), ("ss", 27), ("ff", 85)):
        for n in ns:
            print(column(c, t, n, "read1"), flush=True)
            print(column(c, t, n, "read0"), flush=True)


def column_p(corner, temp, n, case, wire_ff_per_um=0.2, length_um=500.0, keeper_l=1.0, hold_ns=50.0):
    """PMOS read ports on a bitline precharged LOW (for a denser cell using the n-well half of the row): VDD - M2p
    (gate = RWLB, active low) - M1p (gate = tapped net) - RBL. A net at 0 charges RBL; sense inverter output falls.
    read1 = selected net 0 (bitline rises); read0 = selected net 1, every other net 0, their rows off (worst
    leakage up). Weak NMOS keeper (gate = sense output) holds RBL low; NMOS precharge to ground."""
    L = [f"* pcolumn {n} {case} {corner}", f'.lib "{PDK}/libs.tech/ngspice/sky130.lib.spice" {corner}',
         f'.include "{PDK}/libs.ref/sky130_fd_sc_hd/spice/sky130_fd_sc_hd.spice"', f".temp {temp}",
         "Vdd VPWR 0 1.8",
         "Vpre pre 0 PWL(0 1.8 1n 1.8 1.05n 0)",
         f"Cw rbl 0 {wire_ff_per_um * length_um}f",
         f"Xpc rbl pre 0 0 {NF} w=0.65 l=0.15",
         f"Xkp rbl so 0 0 {NF} w=0.42 l={keeper_l}",
         "Xsa rbl 0 0 VPWR VPWR so sky130_fd_sc_hd__inv_1"]
    for k in range(n):
        sel = k == 0
        net = (0 if case == "read1" else 1) if sel else 0
        L.append(f"Vn{k} n{k} 0 {1.8 * net}")
        L.append(f"Vw{k} wb{k} 0 " + ("PWL(0 1.8 1.2n 1.8 1.25n 0)" if sel else "1.8"))
        L.append(f"Xa{k} x{k} wb{k} VPWR VPWR {PF} w=0.42 l=0.15 {G}")
        L.append(f"Xb{k} rbl n{k} x{k} VPWR {PF} w=0.42 l=0.15 {G}")
    if case == "read1":
        L += [".tran 2p 8n", ".meas tran tread TRIG v(wb0) VAL=0.9 FALL=1 TARG v(so) VAL=0.9 FALL=1"]
    else:
        end = 1.25 + hold_ns
        L += [f".tran 20p {end}n", f".meas tran vso FIND v(so) AT={end - 0.01}n",
              f".meas tran vmax MAX v(rbl) FROM=1.3n TO={end - 0.01}n"]
    L.append(".end")
    o = run("\n".join(L))
    if case == "read1":
        t = num(r"\btread", o)
        return dict(port="pmos", corner=corner, temp=temp, n=n, case=case, read_ps=round(1e12 * t, 1) if t else None)
    return dict(port="pmos", corner=corner, temp=temp, n=n, case=case, hold_ns=hold_ns, rbl_max_v=num(r"\bvmax", o),
                so_end_v=num(r"\bvso", o), error=(num(r"\bvso", o) or 1.8) < 0.9)


def main_p():
    for c, t in (("tt", 27), ("ss", 27), ("ff", 85)):
        print(column_p(c, t, 64, "read1"), flush=True)
        print(column_p(c, t, 64, "read0"), flush=True)


if __name__ == "__main__":
    main_p() if sys.argv[1:2] == ["pmos"] else main()
