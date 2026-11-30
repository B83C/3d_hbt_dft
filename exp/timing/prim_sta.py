#!/usr/bin/env python3
"""Post-bond delay cost of pre-bond DFT primitives on one cross-die path (sky130 hd, OpenSTA).

Path: launch flop (die A) -> logic -> driver -> HB net -> receiver logic (die B) -> capture flop.
The HB net carries a lumped capacitance for the bond pad and via. Each variant adds the pre-bond
test structure that a method needs, in its functional (post-bond) configuration:

  base      no DFT
  mux       control reuse (papers 11/13): MUX2 in series before the receiver, select tied functional
  wrapper   dedicated wrapper cell: MUX2 in series plus a boundary scan flop sampling the HB net
  xortap    observation reuse: HB net also drives one XOR2 input (die-A side, papers 11/13)
  tri       candidate: test-only tri-state buffer (ebufn_1) on the HB net, disabled post-bond;
            modelled as its Z-pin capacitance on the net
  tri_einv  same with the smallest inverting tri-state (einvn_0)
  tri_xor   tri on the receiving side plus xortap on the sending side (both pre-bond needs)

Reports the data arrival time at the capture flop and the delay added versus base.
"""
import argparse, itertools, os, re, subprocess, sys

P = "sky130_fd_sc_hd__"


def netlist(variant, drv):
    c = []
    c.append(f"{P}dfxtp_1 ffa (.CLK(clk), .D(din), .Q(qa));")
    c.append(f"{P}nand2_1 la (.A(qa), .B(en), .Y(na));")
    c.append(f"{P}{drv} drv (.A(na), .X(hb));")  # die-A driver onto HB net
    rx_in = "hb"
    if variant in ("mux", "wrapper"):
        c.append(f"{P}mux2_1 cm (.A0(hb), .A1(tq), .S(tsel), .X(hbm));")
        rx_in = "hbm"
    if variant == "wrapper":
        c.append(f"{P}dfxtp_1 wff (.CLK(clk), .D(hb), .Q(wq));")
    if variant in ("xortap", "tri_xor"):
        c.append(f"{P}xor2_1 ox (.A(hb), .B(oq), .X(ox_o));")
    # Tri-state injectors are not instantiated: OpenSTA treats a second driver on a net as a
    # parallel driver and adds its strength, even when disabled. A disabled tri-state is modelled
    # as its output-pin capacitance on the HB net instead (TRI_CAP_FF, from the liberty file).
    c.append(f"{P}nand2_1 rx (.A({rx_in}), .B(en), .Y(rb));")  # die-B receiver
    c.append(f"{P}inv_1 lb (.A(rb), .Y(db));")
    c.append(f"{P}dfxtp_1 ffb (.CLK(clk), .D(db), .Q(qb));")
    wires = sorted(set(re.findall(r"\(\.?\w+\((\w+)\)", " ".join(c)) +
                       re.findall(r"\.\w+\((\w+)\)", " ".join(c))) - {"clk", "din", "en", "tq", "tsel", "teb", "oq"})
    return ("module path (input clk, input din, input en, input tq, input tsel, input teb, input oq);\n"
            + "".join(f"  wire {w};\n" for w in wires) + "".join(f"  {x}\n" for x in c) + "endmodule\n")


TRI_CAP_FF = {"tri": 2.26, "tri_xor": 2.26, "tri_einv": 1.455}  # ebufn_1 / einvn_0 Z pin, tt corner
AREA_UM2 = {"base": 0.0, "mux": 11.26, "wrapper": 11.26 + 20.02, "xortap": 8.76,
            "tri": 10.01, "tri_einv": 5.00, "tri_xor": 10.01 + 8.76}  # added cells only


def run(lib, variant, drv, hb_ff, workdir):
    v = os.path.join(workdir, f"{variant}_{drv}_{hb_ff}.v")
    open(v, "w").write(netlist(variant, drv))
    tcl = f"""
read_liberty {lib}
read_verilog {v}
link_design path
create_clock -name clk -period 10 [get_ports clk]
set_input_delay 0 -clock clk [get_ports {{din en tq tsel teb oq}}]
set_case_analysis 0 [get_ports tsel]
set_case_analysis 1 [get_ports teb]
set_case_analysis 1 [get_ports en]
set_load {(hb_ff + TRI_CAP_FF.get(variant, 0.0)) / 1000.0} [get_nets hb]
report_checks -from [get_pins ffa/CLK] -to [get_pins ffb/D] -format full -digits 4
"""
    t = os.path.join(workdir, f"{variant}_{drv}_{hb_ff}.tcl")
    open(t, "w").write(tcl + "exit\n")
    r = subprocess.run(["sta", "-no_init", "-exit", t], capture_output=True, text=True)
    m = re.search(r"([\d.]+)\s+data arrival time", r.stdout)
    if not m:
        sys.exit(f"STA failed for {variant}:\n{r.stdout[-1500:]}\n{r.stderr[-800:]}")
    return float(m.group(1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lib", required=True)
    ap.add_argument("--workdir", default="prim_work")
    a = ap.parse_args()
    os.makedirs(a.workdir, exist_ok=True)
    variants = ["base", "mux", "wrapper", "xortap", "tri", "tri_einv", "tri_xor"]
    rows = []
    for drv, hb in itertools.product(["buf_1", "buf_2", "buf_4"], [1, 5, 20]):
        base = run(a.lib, "base", drv, hb, a.workdir)
        for var in variants:
            t = run(a.lib, var, drv, hb, a.workdir)
            rows.append((drv, hb, var, t, t - base))
    print("| Driver | HB cap (fF) | Variant | Arrival (ns) | Added (ps) | Added area (um2) |")
    print("|---|---|---|---|---|---|")
    for drv, hb, var, t, d in rows:
        print(f"| {drv} | {hb} | {var} | {t:.4f} | {1000 * d:.1f} | {AREA_UM2[var]:.1f} |")


if __name__ == "__main__":
    main()
