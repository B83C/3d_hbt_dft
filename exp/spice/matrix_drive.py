#!/usr/bin/env python3
"""Control-matrix storage bits that drive the TG injectors (stuck-at), sky130 ngspice, 64-cell columns.

Per pattern: write all rows (row line = write word line, data on write bitlines) -> capture -> read all rows (the same
row lines select the 2T read ports). Each bit's stored value drives the data input of the TG injector of one inbound
net (TG on in pre-bond test, net = 5 fF pad + nand2_1 receiver).

  static   6T: cross-coupled inverters (W/L 0.42/0.15, PMOS 0.42/0.15) + two access NMOS (0.42/0.15) to WBL / WBLB;
           Q drives the TG directly.
  dyn3t    access NMOS (gate = row) charges node S = gate of an inverter (inv_1); the inverter drives the TG.
           (A bare charge node driving the TG directly is rejected: it would share charge with the net through the
           on TG; the inverter isolates it.)
Cases per corner (tt 27, ss 27, ff 85):
  write    flip the selected cell: time from row rise to the TG net crossing 0.9 V (static: write 0 over a 1)
  disturb  row raised as in the read phase, write bitlines precharged high and floating (shared row line): does the
           stored value survive? (static: stored 0; dyn3t: stored 1 and 0)
  hold     dyn3t only: stored 1, row off, write bitline at 0 (worst leakage), 10 us: S droop and inverter output
usage: matrix_drive.py   (prints one dict per case)
"""
import os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import injector  # noqa: E402

PDK = injector.PDK
NF, PF = "sky130_fd_pr__nfet_01v8", "sky130_fd_pr__pfet_01v8"
G = "ad=0.1113 pd=1.37 as=0.1113 ps=1.37"
N = 64


def run(text):
    p = "/tmp/mdrive.sp"; open(p, "w").write(text)
    r = subprocess.run(["ngspice", "-b", p], capture_output=True, text=True)
    return r.stdout + r.stderr


def num(pat, s):
    m = re.search(pat + r"\s*=\s*(-?[\d.]+e[-+]\d+|-?[\d.]+)", s)
    return float(m.group(1)) if m else None


def head(corner, temp):
    return [f'.lib "{PDK}/libs.tech/ngspice/sky130.lib.spice" {corner}',
            f'.include "{PDK}/libs.ref/sky130_fd_sc_hd/spice/sky130_fd_sc_hd.spice"', f".temp {temp}", "Vdd VPWR 0 1.8",
            "Ven en 0 1.8", "Venb enb 0 0"]


def tg_net(src, k):
    """TG injector (on) from src to net k (5 fF pad + nand2_1 receiver)."""
    return [f"Xtn{k} {src} en net{k} 0 {NF} w=0.42 l=0.15 {G}", f"Xtp{k} {src} enb net{k} VPWR {PF} w=0.42 l=0.15 {G}",
            f"Cn{k} net{k} 0 5f", f"Xrx{k} net{k} VPWR 0 0 VPWR VPWR rxo{k} sky130_fd_sc_hd__nand2_1"]


def static_col(corner, temp, case):
    L = [f"* static {case} {corner}"] + head(corner, temp)
    L += ["Cwb wbl 0 100f", "Cwbb wblb 0 100f"]
    if case == "write":   # write 0 into cell 0 holding 1
        L += ["Vwb wbl 0 PWL(0 1.8 0.5n 1.8 0.55n 0)", "Vwbb wblb 0 1.8"]
    else:                 # read phase: bitlines precharged high then floating
        L += ["Vpb pb 0 PWL(0 0 1n 0 1.05n 1.8)", f"Xpw wbl pb VPWR VPWR {PF} w=1.0 l=0.15", f"Xpwb wblb pb VPWR VPWR {PF} w=1.0 l=0.15"]
    for k in range(N):
        sel = k == 0
        L.append(f"Vw{k} w{k} 0 " + ("PWL(0 0 1.2n 0 1.25n 1.8)" if sel else "0"))
        q, qb = f"q{k}", f"qb{k}"
        L += [f"Xp1{k} {q} {qb} VPWR VPWR {PF} w=0.42 l=0.15 {G}", f"Xn1{k} {q} {qb} 0 0 {NF} w=0.42 l=0.15 {G}",
              f"Xp2{k} {qb} {q} VPWR VPWR {PF} w=0.42 l=0.15 {G}", f"Xn2{k} {qb} {q} 0 0 {NF} w=0.42 l=0.15 {G}",
              f"Xa{k} wbl w{k} {q} 0 {NF} w=0.42 l=0.15 {G}", f"Xab{k} wblb w{k} {qb} 0 {NF} w=0.42 l=0.15 {G}"]
        init = 1.8 if (case == "write" and sel) else 0.0  # disturb: stored 0 on the selected cell
        L.append(f".ic v({q})={init} v({qb})={1.8 - init}")
        if sel: L += tg_net(q, k)
    if case == "write":
        L += [".tran 2p 6n", ".meas tran tw TRIG v(w0) VAL=0.9 RISE=1 TARG v(net0) VAL=0.9 FALL=1",
              ".meas tran qend FIND v(q0) AT=5.9n"]
        o = run("\n".join(L + [".end"]))
        t = num(r"\btw", o)
        return dict(cell="static", corner=corner, temp=temp, case=case, write_ps=round(1e12 * t, 1) if t else None, q_end=num(r"\bqend", o))
    L += [".tran 5p 6n", ".meas tran qmax MAX v(q0) FROM=1.2n TO=5.9n", ".meas tran qend FIND v(q0) AT=5.9n"]
    o = run("\n".join(L + [".end"]))
    return dict(cell="static", corner=corner, temp=temp, case=case, q_max=num(r"\bqmax", o), q_end=num(r"\bqend", o),
                flipped=(num(r"\bqend", o) or 0) > 0.9)


def dyn_col(corner, temp, case, stored=1, hold_us=10.0):
    L = [f"* dyn3t {case} {corner}"] + head(corner, temp) + ["Cwb wbl 0 100f"]
    if case == "write":
        L.append("Vwb wbl 0 PWL(0 0 0.5n 0 0.55n 1.8)")           # write 1 into a cell holding 0
    elif case == "disturb":
        L += ["Vpb pb 0 PWL(0 0 1n 0 1.05n 1.8)", f"Xpw wbl pb VPWR VPWR {PF} w=1.0 l=0.15"]
    else:
        L.append("Vwb wbl 0 0")
    for k in range(N):
        sel = k == 0
        if case == "hold":
            L.append(f"Vw{k} w{k} 0 0")
        else:
            L.append(f"Vw{k} w{k} 0 " + ("PWL(0 0 1.2n 0 1.25n 1.8)" if sel else "0"))
        s = f"s{k}"
        L += [f"Xa{k} wbl w{k} {s} 0 {NF} w=0.42 l=0.15 {G}", f"Xi{k} {s} 0 0 VPWR VPWR o{k} sky130_fd_sc_hd__inv_1"]
        init = 0.0 if case == "write" and sel else (1.8 * stored if sel else 0.0)
        L.append(f".ic v({s})={init}")
        if sel: L += tg_net(f"o{k}", k)
    if case == "write":
        L += [".tran 2p 8n", ".meas tran tw TRIG v(w0) VAL=0.9 RISE=1 TARG v(net0) VAL=0.9 FALL=1",
              ".meas tran send FIND v(s0) AT=7.9n"]
        o = run("\n".join(L + [".end"]))
        t = num(r"\btw", o)
        return dict(cell="dyn3t", corner=corner, temp=temp, case=case, write_ps=round(1e12 * t, 1) if t else None, s_written=num(r"\bsend", o))
    if case == "disturb":
        L += [".tran 5p 6n", ".meas tran send FIND v(s0) AT=5.9n", ".meas tran oend FIND v(o0) AT=5.9n"]
        o = run("\n".join(L + [".end"]))
        se = num(r"\bsend", o)
        return dict(cell="dyn3t", corner=corner, temp=temp, case=case, stored=stored, s_end=se, out_end=num(r"\boend", o),
                    corrupted=(se is not None) and ((se < 0.9) if stored else (se > 0.9)))
    end = hold_us * 1000
    L += [f".tran 1n {end}n", f".meas tran send FIND v(s0) AT={end - 1}n", f".meas tran oend FIND v(o0) AT={end - 1}n",
          f".meas tran t09 WHEN v(s0)=0.9 FALL=1"]
    o = run("\n".join(L + [".end"]))
    return dict(cell="dyn3t", corner=corner, temp=temp, case=case, hold_us=hold_us, s_end=num(r"\bsend", o),
                out_end=num(r"\boend", o), s_below_0p9_ns=num(r"\bt09", o))


def main():
    for c, t in (("tt", 27), ("ss", 27), ("ff", 85)):
        print(static_col(c, t, "write"), flush=True)
        print(static_col(c, t, "disturb"), flush=True)
        print(dyn_col(c, t, "write"), flush=True)
        print(dyn_col(c, t, "disturb", stored=1), flush=True)
        print(dyn_col(c, t, "disturb", stored=0), flush=True)
    print(dyn_col("ff", 85, "hold", stored=1), flush=True)
    print(dyn_col("tt", 27, "hold", stored=1), flush=True)


if __name__ == "__main__":
    main()
