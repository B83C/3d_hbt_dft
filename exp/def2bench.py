#!/usr/bin/env python3
"""Convert an Open3DBench logic-on-logic placement (DEF, NanGate45) into a full-scan .bench
netlist plus a die assignment, for the pre-bond experiments.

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
- Nets connected to top-level PINs become primary inputs or outputs.

Outputs: <out>.bench, <out>.die (one die id per gate line, in bench order: 0 bottom, 1 top) and
<out>.iodie (die of each flip-flop pseudo input "I" and pseudo output "O"), <out>.macroin (pseudo inputs that are SRAM read data), <out>.xy and <out>.ioxy
(cell placement, for re-splitting with resplit.py).
"""
import argparse, collections, re, sys


def parse_liberty(path):
    """{cell: {"outputs": {pin: function}, "seq": bool, "clock_pins": set}}"""
    text = open(path).read()
    cells = {}
    for m in re.finditer(r'\n\s*cell\s*\(\s*"?([\w]+)"?\s*\)\s*\{', text):
        name, start = m.group(1), m.end()
        depth, i = 1, start
        while depth:
            c = text[i]
            depth += (c == "{") - (c == "}")
            i += 1
        body = text[start:i]
        seq = bool(re.search(r"\n\s*(ff|latch)\s*\(", body))
        outs, clocks = {}, set()
        for pm in re.finditer(r'\n\s*pin\s*\(\s*"?(\w+)"?\s*\)\s*\{', body):
            pname, ps = pm.group(1), pm.end()
            d, j = 1, ps
            while d:
                d += (body[j] == "{") - (body[j] == "}")
                j += 1
            pbody = body[ps:j]
            direction = re.search(r"direction\s*:\s*(\w+)", pbody)
            func = re.search(r'\bfunction\s*:\s*"([^"]*)"', pbody)
            if re.search(r"clock\s*:\s*true", pbody):
                clocks.add(pname)
            if direction and direction.group(1) == "output":
                outs[pname] = func.group(1) if func else None
        cells[name] = {"outputs": outs, "seq": seq, "clock_pins": clocks}
    return cells


TOK = re.compile(r"\s*([A-Za-z_]\w*|[!&|^()*+']|\d)")


class Expr:
    """Recursive-descent parser for liberty functions -> bench gates."""

    def __init__(self, s, pins, emit):
        self.toks = [t for t in TOK.findall(s)]
        self.k = 0
        self.pins, self.emit = pins, emit

    def peek(self):
        return self.toks[self.k] if self.k < len(self.toks) else None

    def take(self):
        t = self.toks[self.k]
        self.k += 1
        return t

    def parse(self):
        v = self.or_()
        assert self.peek() is None, f"trailing tokens {self.toks[self.k:]}"
        return v

    def or_(self):
        terms = [self.xor_()]
        while self.peek() in ("|", "+"):
            self.take()
            terms.append(self.xor_())
        return terms[0] if len(terms) == 1 else self.emit("OR", terms)

    def xor_(self):
        terms = [self.and_()]
        while self.peek() == "^":
            self.take()
            terms.append(self.and_())
        v = terms[0]
        for t in terms[1:]:
            v = self.emit("XOR", [v, t])
        return v

    def and_(self):
        terms = [self.not_()]
        while self.peek() in ("&", "*") or (self.peek() not in (None, ")", "|", "+", "^")):
            if self.peek() in ("&", "*"):
                self.take()
            terms.append(self.not_())
        return terms[0] if len(terms) == 1 else self.emit("AND", terms)

    def not_(self):
        if self.peek() == "!":
            self.take()
            return self.emit("NOT", [self.not_()])
        v = self.atom()
        while self.peek() == "'":
            self.take()
            v = self.emit("NOT", [v])
        return v

    def atom(self):
        t = self.take()
        if t == "(":
            v = self.or_()
            assert self.take() == ")"
            return v
        if t in ("0", "1"):
            return self.emit("CONST" + t, [])
        return self.pins[t]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("def_file")
    ap.add_argument("liberty")
    ap.add_argument("out")
    a = ap.parse_args()
    lib = parse_liberty(a.liberty)
    text = open(a.def_file).read()
    comps = {}
    sec = text[text.index("\nCOMPONENTS"):text.index("\nEND COMPONENTS")]
    xy = {}
    for m in re.finditer(r"-\s+(\S+)\s+(\S+)(?:\s+\+\s+(?:PLACED|FIXED)\s+\(\s*(-?\d+)\s+(-?\d+)\s*\))?", sec):
        inst, master = m.group(1), m.group(2)
        if m.group(3) is not None:
            xy[inst] = (int(m.group(3)), int(m.group(4)))
        die = 1 if master.endswith("_upper") else 0
        base = re.sub(r"_(upper|bottom)$", "", master)
        comps[inst] = (base, die)
    pins_of = collections.defaultdict(dict)  # inst -> {pin: net}
    pi_nets, po_nets = set(), set()
    hbt = collections.defaultdict(dict)  # HBT instance -> {"BOT": net, "TOP": net}
    raw = []
    nsec = text[text.index("\nNETS"):text.index("\nEND NETS")]
    for m in re.finditer(r"\n-\s+(\S+)(.*?);", nsec, re.S):
        net, body = m.group(1), m.group(2)
        raw.append((net, body))
        for inst, pin in re.findall(r"\(\s*(\S+)\s+(\S+)\s*\)", body):
            if inst.startswith("HBT_"):
                hbt[inst][pin] = net
    alias = {}  # TOP half -> merged name (the BOT half's name without suffix)
    for inst, ends in hbt.items():
        b, tp = ends.get("BOT"), ends.get("TOP")
        merged = re.sub(r"_BOT$", "", b) if b else re.sub(r"_TOP$", "", tp)
        for n in (b, tp):
            if n:
                alias[n] = merged
    n_cross = len(hbt)
    for net, body in raw:
        net = alias.get(net, net)
        for inst, pin in re.findall(r"\(\s*(\S+)\s+(\S+)\s*\)", body):
            if inst == "PIN" or inst.startswith("HBT_"):
                continue
            pins_of[inst][pin] = net
        if "( PIN " in body:
            # direction decided below: driven by a cell -> output, else input
            pi_nets.add(net)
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
    gxy, ioxy = {}, {}  # coordinates of the cell behind each gate / pseudo input-output
    counter = [0]
    for net in sorted(pi_nets):
        if net in driver:
            po_nets.add(net)
        else:
            inputs.append(net)
    skipped = collections.Counter()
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
            for net in [q] + [n for p, n in pins.items() if p in c["outputs"] and p not in ("Q", "QN")]:
                if net is not None:
                    inputs.append(net)          # state bit (or other output) -> pseudo primary input
                    iodie[("I", net)] = die
                    ioxy[("I", net)] = at
            continue

        cxy = xy.get(inst, (0, 0))

        def emit(typ, ins, _die=die, _xy=cxy):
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
    outputs = list(dict.fromkeys(outputs + sorted(po_nets)))
    # pseudo outputs that nothing drives (e.g. a flop D tied to an input) stay valid outputs
    seen_in = set(inputs)
    inputs = [i for i in dict.fromkeys(inputs)]
    used = {i for _, ins in gates.values() for i in ins} | set(outputs)
    undriven = sorted(n for n in used if n not in gates and n not in seen_in)
    inputs += undriven  # nets with no driver (should be rare): treat as primary inputs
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
