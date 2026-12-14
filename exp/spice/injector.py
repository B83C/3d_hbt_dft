#!/usr/bin/env python3
"""Circuit-level check of pre-bond control injectors on a hybrid-bond net (sky130, ngspice).

Net: die-A driver (buf_2) -> HB net (pad capacitance) -> die-B receiver (nand2_1 -> inv_1 load).
Injector variants on the HB net, driven by a scan-cell stand-in (buf_1 from a DC source):
  none  no injector
  mux   series mux2_1 before the receiver, select at functional (papers 11/13)
  einv  sky130 einvn_0 tri-state, output on the net
  tg    custom transmission gate (one 0.42/0.15 nfet + one 0.42/0.15 pfet) between the
        scan-cell stand-in and the net; enable pair shared by all injectors

Measured, per corner:
  tpd     post-bond delay, driver input to receiver output (rise and fall average)
  leak    current through the disabled injector, net held opposite to its source
  fight   net voltage when the injector is wrongly enabled against the driver
  pre     pre-bond: no driver; injector enabled, delay from source to receiver output
  float   receiver supply current if the net floats at mid-rail pre-bond
"""
import os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PDK = subprocess.run("ls -d ~/.ciel/ciel/sky130/versions/*/sky130A | head -1", shell=True,
                     capture_output=True, text=True).stdout.strip()
P = "sky130_fd_sc_hd__"


def deck(corner, variant, mode, src_val, hb_ff=5.0):
    """mode: post | leak | fight | pre | float"""
    L = [f"* injector {variant} {mode} {corner}",
         f'.lib "{PDK}/libs.tech/ngspice/sky130.lib.spice" {corner}',
         f'.include "{PDK}/libs.ref/sky130_fd_sc_hd/spice/sky130_fd_sc_hd.spice"',
         "Vdd VPWR 0 1.8", "Vinj VINJ 0 1.8", "Vrx VRX 0 1.8"]
    # die-A driver, absent pre-bond
    if mode in ("post", "leak", "fight"):
        if mode == "post":
            L.append("Vin din 0 PULSE(0 1.8 200p 30p 30p 2n 4n)")
        else:
            # hold the net opposite to the value the injector would drive (einvn_0 inverts)
            injected = (1 - src_val) if variant == "einv" else src_val
            L.append(f"Vin din 0 {0 if injected else 1.8}")
        L.append(f"Xpre din 0 0 VPWR VPWR dpre {P}buf_1")
        L.append(f"Xdrv dpre 0 0 VPWR VPWR hb {P}buf_2")
    L.append(f"Chb hb 0 {hb_ff}f")
    # scan-cell stand-in driving the injector source
    if mode == "pre":
        L.append("Vsrc sin 0 PULSE(0 1.8 200p 30p 30p 2n 4n)")
    else:
        L.append(f"Vsrc sin 0 {1.8 * src_val}")
    L.append(f"Xsrc sin 0 0 VPWR VPWR src {P}buf_1")
    enabled = mode in ("fight", "pre")
    rx_in = "hb"
    if variant == "mux":
        L.append(f"Vsel sel 0 {1.8 if enabled else 0}")
        L.append(f"Xmux hb src sel 0 0 VINJ VINJ hbm {P}mux2_1")
        rx_in = "hbm"
    elif variant == "einv":
        L.append(f"Vteb teb 0 {0 if enabled else 1.8}")
        L.append(f"Xinj src teb 0 0 VINJ VINJ hb {P}einvn_0")  # inverting: net = !src when enabled
    elif variant == "tg":
        L.append(f"Ven en 0 {1.8 if enabled else 0}")
        L.append(f"Venb enb 0 {0 if enabled else 1.8}")
        L.append("Vtgi src srci 0")  # ammeter in series with the gate
        # junction geometry from the drawn 4-bit cell (../layout/tg4.mag, magic extraction)
        g = "ad=0.1113 pd=1.37 as=0.1113 ps=1.37"
        L.append(f"Xn srci en hb 0 sky130_fd_pr__nfet_01v8 w=0.42 l=0.15 {g}")
        L.append(f"Xp srci enb hb VPWR sky130_fd_pr__pfet_01v8 w=0.42 l=0.15 {g}")
    if mode == "float":
        L.append("Vforce hb 0 0.9")
    L.append(f"Vb rb 0 1.8")
    L.append(f"Xrx {rx_in} rb 0 0 VRX VRX rxo {P}nand2_1")
    L.append(f"Xld rxo 0 0 VPWR VPWR rxl {P}inv_1")
    if mode == "post":
        L += [".tran 1p 4.4n",
              ".meas tran tr TRIG v(din) VAL=0.9 RISE=1 TARG v(rxo) VAL=0.9 FALL=1",
              ".meas tran tf TRIG v(din) VAL=0.9 FALL=1 TARG v(rxo) VAL=0.9 RISE=1"]
    elif mode == "pre":
        inv = variant == "einv"
        L += [".tran 1p 4.4n",
              f".meas tran tr TRIG v(sin) VAL=0.9 RISE=1 TARG v(rxo) VAL=0.9 {'RISE' if inv else 'FALL'}=1",
              f".meas tran tf TRIG v(sin) VAL=0.9 FALL=1 TARG v(rxo) VAL=0.9 {'FALL' if inv else 'RISE'}=1"]
    else:
        L.append(".control\nop\nprint v(hb) i(Vinj) i(Vrx)" +
                 (" i(Vtgi)" if variant == "tg" else "") + "\n.endc")
    L.append(".end")
    return "\n".join(L) + "\n"


def run(text):
    p = "/tmp/inj.sp"
    open(p, "w").write(text)
    r = subprocess.run(["ngspice", "-b", p], capture_output=True, text=True)
    return r.stdout + r.stderr


def num(pat, s):
    m = re.search(pat + r"\s*=\s*(-?[\d.]+e[-+]\d+|-?[\d.]+)", s)
    return float(m.group(1)) if m else None


def main():
    rows = []
    for corner in ("tt", "ss"):
        for v in ("none", "mux", "einv", "tg"):
            o = run(deck(corner, v, "post", 0))
            tr, tf = num(r"\btr", o), num(r"\btf", o)
            row = dict(corner=corner, variant=v, tpd_ps=round(1e12 * (tr + tf) / 2, 1) if tr and tf else None)
            if v in ("einv", "tg"):
                # leakage worst case over source value
                leak = []
                for sv in (0, 1):
                    o = run(deck(corner, v, "leak", sv))
                    if v == "tg":
                        leak.append(abs(num(r"i\(vtgi\)", o.lower()) or 0))
                    else:
                        leak.append(abs(num(r"i\(vinj\)", o.lower()) or 0))
                row["leak_nA"] = round(1e9 * max(leak), 3)
                o = run(deck(corner, v, "fight", 0))  # injector enabled against the driver
                row["fight_net_V"] = num(r"v\(hb\)", o.lower())
                o = run(deck(corner, v, "pre", 0))
                tr, tf = num(r"\btr", o), num(r"\btf", o)
                row["prebond_tpd_ps"] = round(1e12 * (tr + tf) / 2, 1) if tr and tf else None
            if v == "none":
                o = run(deck(corner, v, "float", 0))
                row["float_rx_uA"] = round(1e6 * abs(num(r"i\(vrx\)", o.lower()) or 0), 2)
            rows.append(row)
            print(row, flush=True)


if __name__ == "__main__":
    main()
