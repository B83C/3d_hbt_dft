#!/usr/bin/env python3
"""Convert an Open3DBench logic-on-logic placement (DEF, NanGate45) into a full-scan .bench
netlist plus a die assignment, for the pre-bond experiments.

The DEF, its LEFs and the Liberty file are read by OpenROAD (odb's LEF/DEF reader, OpenSTA's Liberty
reader) through def_dump.tcl, which writes a plain tab-separated dump; this script reads only that dump.

- Top-die cell masters carry the suffix `_upper`, bottom-die ones `_bottom`.
- Cross-die nets are split into `<n>_BOT` and `<n>_TOP` halves joined by a hybrid-bond
  terminal cell (HBT_BOTIN_k / HBT_TOPIN_k, pins BOT and TOP); the halves are merged back.
- Combinational cells become bench gates from their liberty `function` strings
  (!, &, |, ^ and parentheses); multi-output cells give one expression per output.
- Flip-flops and latches are cut for full scan: the state bit Q becomes a pseudo
  primary input, QN becomes NOT(Q) (the two are never independent), and each data or control input (D, RN, SN, ...) a pseudo primary output.
  Clock pins are dropped.
- Tie cells (LOGIC0/LOGIC1) become constant gates.
- SRAM macros (fakeram*) are cut like flip-flops: rd_out* pins become pseudo inputs, other
  pins except clk pseudo outputs.
- Nets connected to top-level PINs become primary inputs or outputs, by the DEF pin direction.
- Repair: where a pin's `+ NET` in the PINS section names a different net than the NETS section connects
  the pin to (`( PIN x )`), odb keeps the PINS net and drops the NETS connection. This script follows
  NETS instead, as a cell drives that net (19 pins over the 12 Open3DBench designs), and warns.

Outputs: <out>.ff (state bit, D net and cell of each flip-flop or latch), <out>.bench, <out>.die (one die id per gate line, in bench order: 0 bottom, 1 top) and
<out>.iodie (die of each flip-flop pseudo input "I" and pseudo output "O"), <out>.macroin (pseudo inputs that are SRAM read data), <out>.xy and <out>.ioxy
(cell placement, for re-splitting with resplit.py).

usage: def2bench.py <def> <liberty> <out> [--plat DIR] [--openroad BIN] [--dump FILE]
  --plat      nangate45_3D platform dir with the LEFs (default $PLAT, else ~/Open3DBench/.../nangate45_3D)
  --dump      reuse an existing dump instead of running OpenROAD
"""
import argparse, collections, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def run_dump(def_file, liberty, plat, openroad, out):
    """Run def_dump.tcl in OpenROAD to write the dump file `out`; its log goes to <out>.log.
    The inputs reach the Tcl script through environment variables (PLAT, DEF, LIB, OUT)."""
    env = dict(os.environ, PLAT=plat, DEF=os.path.abspath(def_file), LIB=os.path.abspath(liberty), OUT=out)
    with open(out + ".log", "w") as log:
        r = subprocess.run([openroad, "-no_init", "-no_splash", "-exit", os.path.join(HERE, "def_dump.tcl")],
                           env=env, stdout=log, stderr=subprocess.STDOUT)
    if r.returncode:
        sys.exit(f"openroad failed ({r.returncode}), see {out}.log")


def read_dump(path):
    """Parse the tab-separated dump written by def_dump.tcl (record format in its header).
    Liberty ports are folded into one entry per cell: which outputs it has and their functions,
    whether it holds state (flip-flop or latch) and which pins are clocks. Exits if the end marker is missing.
    -> lib {cell: {"outputs": {pin: function or None}, "seq": bool, "clock_pins": set}},
    comps [(inst, master, (x, y) or None)], nets [(net, [(inst, pin)], [(pin, direction)])]"""
    lib, comps, nets = {}, [], []
    ports = None
    done = False
    for line in open(path):
        f = line.rstrip("\n").split("\t")
        k = f[0]
        if k == "T":
            nets[-1][1].append((f[1], f[2]))
        elif k == "C":
            comps.append((f[1], f[2], (int(f[3]), int(f[4])) if f[3] else None))
        elif k == "N":
            nets.append((f[1], [], []))
        elif k == "B":
            nets[-1][2].append((f[1], f[2]))
        elif k == "L":
            ports = lib[f[1]] = []
        elif k == "P":
            ports.append((f[1], f[2], f[3] == "1", f[4]))
        elif k == "E":
            done = True
    if not done:
        sys.exit(f"{path}: truncated dump (no end marker)")
    cells = {}
    for name, ps in lib.items():
        internal = {p for p, d, _, _ in ps if d == "internal"}
        outs = {p: (fn or None) for p, d, _, fn in ps if d in ("output", "tristate")}
        # state: an output is a function of the ff/latch state (IQ, IQN). Clock gates (statetable, output
        # GCK with no function) are not state.
        seq = any(set(re.findall(r"[A-Za-z_]\w*", fn or "")) & internal for fn in outs.values())
        cells[name] = {"outputs": outs, "seq": seq, "clock_pins": {p for p, _, c, _ in ps if c}}
    return cells, comps, nets


PIN_REF = re.compile(r"\(\s*PIN\s+(\S+)\s*\)")


def def_pin_nets(def_file):
    """Top-level pin -> net, from the `( PIN x )` references in the NETS section of the DEF (not
    SPECIALNETS). Only this narrow piece of the DEF is read here; everything else comes from odb."""
    pin_net, net, in_nets = {}, None, False
    for line in open(def_file):
        t = line.lstrip()
        if not in_nets:
            in_nets = t.startswith("NETS ")
            continue
        if t.startswith("END NETS"):
            break
        if t.startswith("- "):
            net = t.split()[1]
        for pin in PIN_REF.findall(t):
            pin_net[pin] = net
    return pin_net


def repair_pins(nets, pin_net):
    """Move each top-level pin that odb put on a different net than the NETS section to the NETS net
    (see the module docstring). `nets` is read_dump's list, changed in place; returns the moved pins."""
    where = {}  # pin -> (index in nets, direction)
    for k, (_, _, bterms) in enumerate(nets):
        for pin, d in bterms:
            where[pin] = (k, d)
    index = {name: k for k, (name, _, _) in enumerate(nets)}
    moved = []
    for pin, (k, d) in where.items():
        want = pin_net.get(pin)
        if want is None or want == nets[k][0] or want not in index:
            continue
        nets[k][2].remove((pin, d))
        nets[index[want]][2].append((pin, d))
        moved.append((pin, nets[k][0], want))
    return moved


TOK = re.compile(r"\s*([A-Za-z_]\w*|[!&|^()*+']|\d)")


class Expr:
    """Recursive-descent parser for one Liberty `function` string; builds bench gates as it parses.

    Grammar, lowest precedence first:  or := xor ('|' | '+') xor ...;  xor := and '^' and ...;
    and := not ('&' | '*' | juxtaposition) not ...;  not := '!' not | atom "'"*;  atom := '(' or ')' | 0 | 1 | pin.
    `pins` maps each cell pin name to the bench net connected to it; `emit(type, inputs)` creates a
    gate and returns its net name. Each rule returns the net carrying its value."""

    def __init__(self, s, pins, emit):
        self.toks = [t for t in TOK.findall(s)]
        self.k = 0
        self.pins, self.emit = pins, emit

    def peek(self):
        """Next token without consuming it; None at the end."""
        return self.toks[self.k] if self.k < len(self.toks) else None

    def take(self):
        """Consume and return the next token."""
        t = self.toks[self.k]
        self.k += 1
        return t

    def parse(self):
        """Parse the whole function; returns the net of its value."""
        v = self.or_()
        assert self.peek() is None, f"trailing tokens {self.toks[self.k:]}"
        return v

    def or_(self):
        """OR of xor terms: one n-input OR gate."""
        terms = [self.xor_()]
        while self.peek() in ("|", "+"):
            self.take()
            terms.append(self.xor_())
        return terms[0] if len(terms) == 1 else self.emit("OR", terms)

    def xor_(self):
        """XOR of and terms: a chain of 2-input XOR gates."""
        terms = [self.and_()]
        while self.peek() == "^":
            self.take()
            terms.append(self.and_())
        v = terms[0]
        for t in terms[1:]:
            v = self.emit("XOR", [v, t])
        return v

    def and_(self):
        """AND of not terms: one n-input AND gate. Liberty also allows AND by juxtaposition ("A B")."""
        terms = [self.not_()]
        while self.peek() in ("&", "*") or (self.peek() not in (None, ")", "|", "+", "^")):
            if self.peek() in ("&", "*"):
                self.take()
            terms.append(self.not_())
        return terms[0] if len(terms) == 1 else self.emit("AND", terms)

    def not_(self):
        """Prefix NOT (!A) or postfix NOT (A'), possibly repeated."""
        if self.peek() == "!":
            self.take()
            return self.emit("NOT", [self.not_()])
        v = self.atom()
        while self.peek() == "'":
            self.take()
            v = self.emit("NOT", [v])
        return v

    def atom(self):
        """Parenthesised expression, constant 0/1 (a tie gate) or a pin (its net)."""
        t = self.take()
        if t == "(":
            v = self.or_()
            assert self.take() == ")"
            return v
        if t in ("0", "1"):
            return self.emit("CONST" + t, [])
        return self.pins[t]


def main():
    """Convert one DEF. Steps: dump through OpenROAD, merge the halves of each cross-die net, find the
    driver of every net, classify top-level pins, turn each cell into bench gates or scan cuts, then
    write the bench and its side files."""
    ap = argparse.ArgumentParser()
    ap.add_argument("def_file")
    ap.add_argument("liberty")
    ap.add_argument("out")
    ap.add_argument("--plat", default=os.environ.get(
        "PLAT", os.path.expanduser("~/Open3DBench/OpenROAD-3D/flow/platforms/nangate45_3D")))
    ap.add_argument("--openroad", default="openroad")
    ap.add_argument("--dump", help="read this dump instead of running OpenROAD")
    a = ap.parse_args()
    dump = a.dump
    if dump is None:
        dump = a.out + ".dump"
        run_dump(a.def_file, a.liberty, a.plat, a.openroad, dump)
    lib, comp_list, nets = read_dump(dump)
    moved = repair_pins(nets, def_pin_nets(a.def_file))
    if moved:
        print(f"warning: {len(moved)} pin(s) on a different net in PINS than in NETS, NETS followed: "
              + " ".join(f"{p} ({old}->{new})" for p, old, new in moved[:10]), file=sys.stderr)
    # components: library cell without its die suffix, die (0 bottom, 1 top), placement; note the HBT cells
    comps, xy, hbt_inst = {}, {}, set()
    for inst, master, at in comp_list:
        if at is not None:
            xy[inst] = at
        die = 1 if master.endswith("_upper") else 0
        base = re.sub(r"_(upper|bottom)$", "", master)
        comps[inst] = (base, die)
        if base.startswith("HBT_"):
            hbt_inst.add(inst)
    pins_of = collections.defaultdict(dict)  # inst -> {pin: net}
    pin_dir = {}  # net on a top-level pin -> set of DEF pin directions
    po_nets = set()
    hbt = collections.defaultdict(dict)  # HBT instance -> {"BOT": net, "TOP": net}
    # merge cross-die nets: each HBT cell joins a <n>_BOT and a <n>_TOP net; both become <n>
    for net, terms, bterms in nets:
        for inst, pin in terms:
            if inst in hbt_inst:
                hbt[inst][pin] = net
    alias = {}  # TOP half -> merged name (the BOT half's name without suffix)
    for inst, ends in hbt.items():
        b, tp = ends.get("BOT"), ends.get("TOP")
        merged = re.sub(r"_BOT$", "", b) if b else re.sub(r"_TOP$", "", tp)
        for n in (b, tp):
            if n:
                alias[n] = merged
    n_cross = len(hbt)
    # connectivity on the merged nets (HBT pins dropped) and the DEF direction of top-level pins
    for net, terms, bterms in nets:
        net = alias.get(net, net)
        for inst, pin in terms:
            if inst in hbt_inst:
                continue
            pins_of[inst][pin] = net
        if bterms:
            pin_dir.setdefault(net, set()).update(d for _, d in bterms)
    # find net drivers
    driver = {}
    for inst, (base, die) in comps.items():
        if base.startswith("fakeram"):
            for pin, net in pins_of[inst].items():
                if pin.startswith("rd_out"):
                    driver[net] = inst
            continue
        c = lib.get(base)
        if c is None:
            continue
        for pin, net in pins_of[inst].items():
            if pin in c["outputs"]:
                driver[net] = inst
    inputs, outputs, gates, gdie = [], [], collections.OrderedDict(), {}
    macro_in = []  # pseudo inputs from SRAM read data: not scan flip-flops, so no scan chain observes them
    iodie = {}  # pseudo input/output net -> die of the flip-flop it belongs to
    ffmap = []  # (state bit, D net, cell) per flip-flop or latch: next state = D, set/reset held inactive in test
    gxy, ioxy = {}, {}  # coordinates of the cell behind each gate / pseudo input-output
    counter = [0]  # running number for generated gate names (_g<k>_) and unnamed state bits (_q<k>_)
    # top-level pins -> primary inputs / outputs
    for net in sorted(pin_dir):
        d = pin_dir[net]
        if "INPUT" in d:
            inputs.append(net)
        if "OUTPUT" in d:
            po_nets.add(net)
        if not d & {"INPUT", "OUTPUT"}:  # INOUT or FEEDTHRU: by whether a cell drives it
            (po_nets.add(net) if net in driver else inputs.append(net))
    floating = sorted(n for n in po_nets if n not in driver)
    if floating:  # e.g. a DEF whose PINS section puts the pin on a net that NETS does not connect to it
        print(f"warning: {len(floating)} output pin net(s) with no driver: {' '.join(floating[:10])}", file=sys.stderr)
    skipped = collections.Counter()
    # one pass over the cells: SRAM macros and flip-flops become scan cuts, combinational cells bench gates
    for inst, (base, die) in comps.items():
        pins = pins_of[inst]
        if base.startswith("fakeram"):
            # SRAM macro: cut like a flip-flop (assumes memory test/bypass access):
            # read-data pins are pseudo inputs, every other pin except the clock a pseudo output
            for pin, net in pins.items():
                if pin.startswith("rd_out"):
                    inputs.append(net)
                    macro_in.append(net)
                    iodie[("I", net)] = die
                    ioxy[("I", net)] = xy.get(inst, (0, 0))
                elif pin != "clk":
                    outputs.append(net)
                    iodie[("O", net)] = die
                    ioxy[("O", net)] = xy.get(inst, (0, 0))
            continue
        c = lib.get(base)
        if c is None or not c["outputs"]:
            skipped[base] += 1  # fillers, taps, HBTs
            continue
        if c["seq"]:
            at = xy.get(inst, (0, 0))
            q = pins.get("Q")
            if q is None and "QN" in pins:
                counter[0] += 1
                q = f"_q{counter[0]}_"          # Q pin has no net: name the state bit
            for pin, net in pins.items():
                if pin == "QN" and "QN" in c["outputs"]:
                    gates[net] = ("NOT", [q])   # QN is never independent of Q
                    gdie[net], gxy[net] = die, at
                elif pin not in c["outputs"] and pin not in c["clock_pins"]:
                    outputs.append(net)         # D, RN, SN, ... -> pseudo primary output
                    iodie[("O", net)] = die
                    ioxy[("O", net)] = at
            if q is not None and pins.get("D") is not None:
                ffmap.append((q, pins["D"], base))
            for net in [q] + [n for p, n in pins.items() if p in c["outputs"] and p not in ("Q", "QN")]:
                if net is not None:
                    inputs.append(net)          # state bit (or other output) -> pseudo primary input
                    iodie[("I", net)] = die
                    ioxy[("I", net)] = at
            continue

        # combinational cell: one gate tree per output pin, ending in a BUFF named after the output net
        cxy = xy.get(inst, (0, 0))

        def emit(typ, ins, _die=die, _xy=cxy):
            """Create one internal gate of this cell (named _g<k>_) on its die and placement; return its name."""
            counter[0] += 1
            name = f"_g{counter[0]}_"
            if typ.startswith("CONST"):
                gates[name] = ("VDD" if typ == "CONST1" else "GND", [])
            else:
                gates[name] = (typ, ins)
            gdie[name] = _die
            gxy[name] = _xy
            return name

        for opin, func in c["outputs"].items():
            net = pins.get(opin)
            if net is None or func is None:
                continue
            pinmap = {p: n for p, n in pins.items()}
            for p in re.findall(r"[A-Za-z_]\w*", func):
                if p not in pinmap:
                    pinmap[p] = emit("CONST0", [])  # unconnected input pin: tie low
            v = Expr(func, pinmap, emit).parse()
            gates[net] = ("BUFF", [v])
            gdie[net] = die
            gxy[net] = cxy
    # final input/output lists, de-duplicated in first-seen order
    outputs = list(dict.fromkeys(outputs + sorted(po_nets)))
    # pseudo outputs that nothing drives (e.g. a flop D tied to an input) stay valid outputs
    seen_in = set(inputs)
    inputs = [i for i in dict.fromkeys(inputs)]
    used = {i for _, ins in gates.values() for i in ins} | set(outputs)
    undriven = sorted(n for n in used if n not in gates and n not in seen_in)
    inputs += undriven  # nets with no driver (should be rare): treat as primary inputs
    # write the bench and the side files; .die and .xy follow the bench gate order
    with open(a.out + ".bench", "w") as f:
        f.write(f"# from {a.def_file}\n")
        f.write("".join(f"INPUT({i})\n" for i in inputs))
        f.write("".join(f"OUTPUT({o})\n" for o in outputs))
        for g, (t, ins) in gates.items():
            if t in ("VDD", "GND"):
                f.write(f"{g} = {t.lower()}\n")
            else:
                f.write(f"{g} = {t}({', '.join(ins)})\n")
    with open(a.out + ".die", "w") as f:
        f.write("\n".join(str(gdie[g]) for g in gates) + "\n")
    with open(a.out + ".iodie", "w") as f:  # die of each flip-flop pseudo input/output
        f.write("".join(f"{k} {n} {d}\n" for (k, n), d in iodie.items()))
    with open(a.out + ".macroin", "w") as f:  # pseudo inputs that are SRAM read data, not flip-flop Qs
        f.write("".join(f"{n}\n" for n in dict.fromkeys(macro_in)))
    with open(a.out + ".ff", "w") as f:  # state bit -> D net, for unrolling two clock cycles (launch-on-capture)
        f.write("".join(f"{q} {dn} {cell}\n" for q, dn, cell in ffmap))
    with open(a.out + ".xy", "w") as f:  # placement of the cell behind each gate, bench order
        f.write("".join(f"{gxy[g][0]} {gxy[g][1]}\n" for g in gates))
    with open(a.out + ".ioxy", "w") as f:  # placement of each flip-flop / macro pseudo input/output
        f.write("".join(f"{k} {n} {x} {y}\n" for (k, n), (x, y) in ioxy.items()))
    cells_comb = sum(1 for i, (b, d) in comps.items() if b in lib and lib[b]["outputs"] and not lib[b]["seq"])
    cells_seq = sum(1 for i, (b, d) in comps.items() if b in lib and lib[b]["seq"])
    print(f"cells: {len(comps)} (comb {cells_comb}, seq {cells_seq}); bench gates {len(gates)}; "
          f"inputs {len(inputs)} (undriven {len(undriven)}); outputs {len(outputs)}; "
          f"top-die cells {sum(d for b, d in comps.values())}; HBT cross-die nets {n_cross}; "
          f"skipped {dict(skipped.most_common(6))}")


if __name__ == "__main__":
    main()
