#!/usr/bin/env python3
"""Chip-level post-bond timing cost of pre-bond DFT schemes on ITC99 designs (sky130, OpenSTA).

Steps (run inside the Difetto/LibreLane Nix shell):
  1. bench -> generic Verilog (flops on one clock) -> Yosys + ABC map to sky130_fd_sc_hd under a delay target.
  2. Partition the mapped netlist into 2 dies with KaHyPar (k min-cut blocks, random die per block).
  3. Build variants by editing the netlist:
       See VARIANTS. Control on the receiving side is a MUX2 in series (papers 11/13) or a disabled
       tri-state injector, modelled as its Z-pin capacitance. Observation on the sending side is an
       XOR2 input on the net (papers 11/13) or a buf_1 tap. Every cross-die net also carries the HB
       pad capacitance.
  4. STA at a clock period equal to the base design's critical delay. Report worst slack, total
     negative slack, violating endpoints and the minimum period of each variant.
"""
import argparse, collections, json, os, random, re, subprocess, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from prebond_exp import parse_bench  # noqa: E402

P = "sky130_fd_sc_hd__"
TRI_CAP_PF = 0.00226  # ebufn_1 Z pin, tt
PORTS_OUT = {"X", "Y", "Q", "Q_N", "Z", "HI", "LO"}
OUTNET = {}  # (instance, output pin) -> net


def bench_to_verilog(path, out):
    inputs, outputs, gates = parse_bench(path)
    ops = {"AND": " & ", "OR": " | ", "NAND": " & ", "NOR": " | ", "XOR": " ^ ", "XNOR": " ^ "}
    w = lambda n: "n_" + re.sub(r"\W", "_", n)
    L = [f"module top(input clk, {', '.join('input ' + w(i) for i in inputs)}, "
         f"{', '.join('output ' + w(o) + '_o' for o in outputs)});"]
    regs = [g for g, (t, _) in gates.items() if t == "DFF"]
    wires = [g for g, (t, _) in gates.items() if t != "DFF"]
    L += [f"  reg {w(r)};" for r in regs] + [f"  wire {w(x)};" for x in wires]
    for g, (t, a) in gates.items():
        a = [w(x) for x in a]
        if t == "DFF":
            L.append(f"  always @(posedge clk) {w(g)} <= {a[0]};")
        elif t == "NOT":
            L.append(f"  assign {w(g)} = ~{a[0]};")
        elif t in ("BUFF", "BUF"):
            L.append(f"  assign {w(g)} = {a[0]};")
        else:
            e = ops[t].join(a)
            L.append(f"  assign {w(g)} = {'~(' + e + ')' if t in ('NAND', 'NOR', 'XNOR') else e};")
    L += [f"  assign {w(o)}_o = {w(o)};" for o in outputs]
    L.append("endmodule")
    open(out, "w").write("\n".join(L) + "\n")


def synth(vin, vout, lib, delay_ps, log):
    ys = f"""read_verilog {vin}
synth -flatten -top top
dfflibmap -liberty {lib}
abc -D {delay_ps} -liberty {lib}
opt_clean -purge
hilomap -hicell {P}conb_1 HI -locell {P}conb_1 LO
setundef -zero
splitnets -ports
opt_clean -purge
stat -liberty {lib}
write_verilog -noattr -noexpr {vout}
"""
    r = subprocess.run(["yosys", "-q", "-l", log, "-p", ys], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr[-2000:])


INST = re.compile(r"^\s*(sky130_fd_sc_hd__\w+)\s+(\S+)\s*\((.*?)\);", re.S | re.M)
PIN = re.compile(r"\.(\w+)\(([^()]*)\)")


def parse_mapped(path):
    text = open(path).read()
    # replace escaped identifiers (\foo[3] ) with plain ones so names survive rewriting and STA lookup
    text = re.sub(r"\\(\S+)\s", lambda m: "e_" + re.sub(r"\W", "_", m.group(1)) + " ", text)
    ms = list(INST.finditer(text))
    head = text[:ms[0].start()]
    tail = text[ms[-1].end():]
    tail = tail[:tail.rfind("endmodule")]
    insts = []
    for m in ms:
        pins = {p: n.strip() for p, n in PIN.findall(m.group(3))}
        insts.append((m.group(1), m.group(2), pins))
    return text, (head, tail), insts


def partition(insts, k, seed, config):
    import kahypar
    nets = collections.defaultdict(set)
    for vi, (_, _, pins) in enumerate(insts):
        for p, n in pins.items():
            if n and not n.startswith("1'"):
                nets[n].add(vi)
    edges = [sorted(v) for n, v in nets.items() if len(v) > 1 and n != "clk"]
    idx, flat = [0], []
    for e in edges:
        flat += e
        idx.append(len(flat))
    h = kahypar.Hypergraph(len(insts), len(edges), idx, flat, k, [1] * len(edges), [1] * len(insts))
    ctx = kahypar.Context()
    ctx.loadINIconfiguration(config)
    ctx.setK(k); ctx.setEpsilon(0.03); ctx.setSeed(seed); ctx.suppressOutput(True)
    kahypar.partition(h, ctx)
    blk = [h.blockID(v) for v in range(len(insts))]
    rng = random.Random(seed)
    if k == 2:
        return blk
    size = collections.Counter(blk); load = [0, 0]; m = {}
    for b in sorted(range(k), key=lambda b: (-size[b], rng.random())):
        d = 0 if load[0] <= load[1] else 1
        m[b] = d; load[d] += size[b]
    return [m[b] for b in blk]


def cross_nets(insts, die):
    drv, sinks = {}, collections.defaultdict(list)
    for vi, (cell, name, pins) in enumerate(insts):
        for p, n in pins.items():
            if not n or n.startswith("1'") or n == "clk":
                continue
            if p in PORTS_OUT:
                drv[n] = vi
            else:
                sinks[n].append((vi, p))
    cross = {}
    for n, d in drv.items():
        far = [(vi, p) for vi, p in sinks[n] if die[vi] != die[d]]
        if far:
            cross[n] = far
    return cross


VARIANTS = {  # name: (control primitive on receiving side, observation primitive on sending side)
    "base": (None, None),
    "ctl_mux": ("mux", None),
    "ctl_tri": ("tri", None),
    "obs_xor": (None, "xor"),
    "obs_buf": (None, "buf"),
    "reuse": ("mux", "xor"),      # papers 11/13: MUX control, XOR-into-scan-cell observation
    "proposed": ("tri", "buf"),   # tri-state injector + min-size buffer tap feeding the XOR tree
    "proposed_small": ("tri0", "buf"),  # same with the smallest tri-state, einvn_0
    "lean": ("tri0", "xor"),      # smallest tri-state + XOR compaction leaf directly on the net
}
TRI_CAPS_PF = {"tri": TRI_CAP_PF, "tri0": 0.001455}  # ebufn_1 / einvn_0 Z pin, tt


def write_variant(path, head, insts, cross, variant):
    ctl, obs = VARIANTS[variant]
    rx_rename = {}  # (inst index, pin) -> new net
    extra = []
    if ctl == "mux":
        for j, (n, far) in enumerate(cross.items()):
            m = f"dft_m_{j}"
            extra.append(f"  {P}mux2_1 dft_mux_{j} (.A0({n}), .A1(dft_tq), .S(dft_tsel), .X({m}));")
            for vi, p in far:
                rx_rename[(vi, p)] = m
    for j, n in enumerate(cross):
        if obs == "xor":
            extra.append(f"  {P}xor2_1 dft_xor_{j} (.A({n}), .B(dft_oq), .X(dft_xo_{j}));")
        elif obs == "buf":
            extra.append(f"  {P}buf_1 dft_tap_{j} (.A({n}), .X(dft_xo_{j}));")
    body = []
    for vi, (cell, name, pins) in enumerate(insts):
        ps = ", ".join(f".{p}({rx_rename.get((vi, p), n)})" for p, n in pins.items())
        body.append(f"  {cell} {name} ({ps});")
    new_wires = sorted({w for line in extra for w in re.findall(r"\.(?:X)\((dft_\w+)\)", line)})
    head, tail = head
    h = head.replace("module top(", "module top(dft_tq, dft_tsel, dft_oq, ", 1)
    h += "  input dft_tq, dft_tsel, dft_oq;\n" + "".join(f"  wire {w};\n" for w in new_wires)
    open(path, "w").write(h + "\n".join(body + extra) + "\n" + tail + "endmodule\n")


def sta(lib, vpath, cross, variant, hb_pf, period, workdir, tag, want_path=False):
    extra_c = TRI_CAPS_PF.get(VARIANTS[variant][0], 0.0)
    loads = [f"set_load {hb_pf + extra_c:.6f} [get_nets {{{n}}}]" for n in cross]
    open(os.path.join(workdir, f"{tag.replace('_probe', '')}_{variant}.loads.tcl"), "w").write("\n".join(loads) + "\n")
    tcl = f"""read_liberty {lib}
read_verilog {vpath}
link_design top
create_clock -name clk -period {period} [get_ports clk]
set_input_delay 0 -clock clk [delete_from_list [all_inputs] [get_ports clk]]
set_output_delay 0 -clock clk [all_outputs]
set_case_analysis 0 [get_ports dft_tsel]
{chr(10).join(loads)}
report_worst_slack -max -digits 4
report_tns -digits 4
report_checks -path_delay max -group_path_count 1000000 -endpoint_path_count 1 -format end -slack_max 0 -digits 4
{"report_checks -path_delay max -digits 4" if want_path else ""}
exit
"""
    t = os.path.join(workdir, f"{tag}_{variant}.tcl")
    open(t, "w").write(tcl)
    r = subprocess.run(["sta", "-no_init", "-exit", t], capture_output=True, text=True)
    out = {}
    m1 = re.search(r"worst slack(?: max)?\s+(-?[\d.]+)", r.stdout)
    m2 = re.search(r"^tns(?: max)?\s+(-?[\d.]+)", r.stdout, re.M)
    if not (m1 and m2):
        sys.exit(f"STA failed ({variant}):\n{r.stdout[-2500:]}\n{r.stderr[-1500:]}")
    out["WNS"], out["TNS"] = float(m1.group(1)), float(m2.group(1))
    out["VIOL"] = r.stdout.count("(VIOLATED)")
    if want_path:
        rep = r.stdout[r.stdout.rfind("Startpoint:"):]
        outpins = re.findall(r"\s(\S+)/(\w+) \(sky130", rep)
        nets = [OUTNET.get((i, p)) for i, p in outpins if p in PORTS_OUT]
        out["path_nets"] = len(nets)
        out["path_cross"] = sum(1 for n in nets if n in cross)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("bench")
    ap.add_argument("--lib", required=True)
    ap.add_argument("--config", required=True)
    ap.add_argument("--ks", default="16,1024")
    ap.add_argument("--delay-ps", type=int, default=3000)
    ap.add_argument("--hb-ff", type=float, default=5.0)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--workdir", default="chip_work")
    a = ap.parse_args()
    os.makedirs(a.workdir, exist_ok=True)
    name = os.path.basename(a.bench).split(".")[0]
    gv = os.path.join(a.workdir, f"{name}_generic.v")
    mv = os.path.join(a.workdir, f"{name}_mapped.v")
    if not os.path.exists(mv):
        bench_to_verilog(a.bench, gv)
        synth(gv, mv, a.lib, a.delay_ps, os.path.join(a.workdir, f"{name}_yosys.log"))
    text, head, insts = parse_mapped(mv)
    for _, iname, pins in insts:
        for pp, n in pins.items():
            if pp in PORTS_OUT:
                OUTNET[(iname, pp)] = n
    hb_pf = a.hb_ff / 1000.0
    for k in map(int, a.ks.split(",")):
        die = partition(insts, k, a.seed, a.config)
        cross = cross_nets(insts, die)
        tag = f"{name}_k{k}"
        n_end = sum(1 for c, _, _ in insts if "df" in c) + head[0].count("output ")
        paths = {}
        for v in VARIANTS:
            paths[v] = os.path.join(a.workdir, f"{tag}_{v}.v")
            write_variant(paths[v], head, insts, cross, v)
        # base critical delay sets the clock: period = 100 ns minus worst slack at 100 ns
        probe = sta(a.lib, paths["base"], cross, "base", hb_pf, 100.0, a.workdir, tag + "_probe", True)
        period = round(100.0 - probe["WNS"], 4)
        for v in VARIANTS:
            r = sta(a.lib, paths[v], cross, v, hb_pf, period, a.workdir, tag)
            rec = dict(bench=name, k=k, cells=len(insts), cross_nets=len(cross),
                       cross_per_cell=round(len(cross) / len(insts), 4),
                       crit_path_nets=probe["path_nets"], crit_path_crossings=probe["path_cross"],
                       variant=v, period_ns=period,
                       wns_ns=round(r["WNS"], 4), tns_ns=round(r["TNS"], 3),
                       viol_endpoints=int(r["VIOL"]), endpoints=n_end,
                       min_period_ns=round(period - r["WNS"], 4),
                       fmax_loss_pct=round(100 * (1 - period / (period - r["WNS"])), 2))
            print(json.dumps(rec), flush=True)


if __name__ == "__main__":
    main()
