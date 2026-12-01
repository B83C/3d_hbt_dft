#!/usr/bin/env python3
"""Step-by-step walkthrough: wrong and right results side by side, all computed when you run it.

Uses the pipeline's own code (parse_bench, build_die, Die, assign, build_netlist, fsim), the old
converter from git history, and the original and fixed Quaigh. Writes out/index.html and the
circuits it used (out/*.bench). Every step checks itself: the script stops with an error if a
wrong result no longer differs from the right one.
"""
import argparse, html, itertools, json, os, random, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); EXP = os.path.dirname(HERE); ROOT = os.path.dirname(EXP)
sys.path.insert(0, EXP)
import fsim
from fsim import FaultSim, read_patterns
from prebond_exp import parse_bench, build_die
from reuse_exp import Die, assign, build_netlist, read_partition

ap = argparse.ArgumentParser()
ap.add_argument("--stock"); ap.add_argument("--fixed"); ap.add_argument("--real", action="store_true")
A = ap.parse_args()
OUT = os.path.join(HERE, "out"); os.makedirs(OUT, exist_ok=True)
steps, panels = [], {}
esc = html.escape
pct = lambda k, n: f"{100 * k / n:.1f} %"


def save(name, text):
    p = os.path.join(OUT, name)
    with open(p, "w") as f: f.write(text)
    return p


def patterns_for(inputs, x=()):
    """Every combination of the known inputs; X inputs get a placeholder 0."""
    known = [i for i in inputs if i not in x]
    assert len(known) <= 6
    for bits in itertools.product("01", repeat=len(known)):
        d = dict(zip(known, bits))
        yield "".join(d.get(i, "0") for i in inputs)


def faults_of(fs, sites, gates):
    f = [(s, v) for s in sites for v in (0, 1)]
    return f + [(g, k, v) for g in gates for k, i in enumerate(fs.gates[g][1]) if len(fs.users[i]) > 1 for v in (0, 1)]


def detected(fs, f):
    return fs.detects(*f) if len(f) == 2 else fs.detects_branch(*f)


def fname(fs, f):
    return f"{f[0]} stuck at {f[1]}" if len(f) == 2 else f"{fs.gates[f[0]][1][f[1]]} (at {f[0]}) stuck at {f[2]}"


def faulty_values(fs, f):
    """All values with the fault present. An independent full simulation that cross-checks fsim."""
    const = (fs.full, 0) if f[-1] else (0, fs.full)
    val = {i: fs.val[i] for i in fs.inputs}
    if len(f) == 2 and f[0] in val: val[f[0]] = const
    for g in fs.order:
        t, ins = fs.gates[g]
        if t in ("VDD", "GND"): val[g] = fs.val[g]
        else: val[g] = fsim._eval(t, [const if len(f) == 3 and g == f[0] and k == f[1] else val[i] for k, i in enumerate(ins)])
        if len(f) == 2 and g == f[0]: val[g] = const
    det = 0
    for o in fs.outputs: det |= (fs.val[o][0] & val[o][1]) | (fs.val[o][1] & val[o][0])
    assert det == detected(fs, f), ("the two simulators disagree", f)
    return val


def analyse(path, x=(), sites=None, branch=None, pats=None):
    i, o, g = parse_bench(path)
    fs = FaultSim(i, o, g); pats = list(patterns_for(i, x)) if pats is None else pats
    fs.good(pats, x)
    if sites is None: sites = [n for n in list(i) + list(g) if n not in x]
    faults = faults_of(fs, sites, list(g) if branch is None else branch)
    return fs, pats, faults, {f for f in faults if not detected(fs, f)}


def draw(fs, hot=(), colour=None):
    """Layered SVG drawing. Value labels are filled in by the page."""
    lvl = {i: 0 for i in fs.inputs}
    for g in fs.order: lvl[g] = 1 + max([lvl[i] for i in fs.gates[g][1]], default=0)
    cols = {}
    for n, l in lvl.items(): cols.setdefault(l, []).append(n)
    W, H, DX, DY = 92, 38, 168, 64
    y = {n: k * DY for k, n in enumerate(cols[0])}
    tall = max(len(c) for c in cols.values())
    for l in sorted(cols):
        if l:
            want = {n: sum(y[i] for i in fs.gates[n][1]) / max(1, len(fs.gates[n][1])) for n in cols[l]}
            cols[l].sort(key=lambda n: want[n])
        span = (tall - len(cols[l])) * DY / 2
        for k, n in enumerate(cols[l]): y[n] = 24 + span + k * DY
    pos = {n: (12 + lvl[n] * DX, y[n]) for n in lvl}
    s = []
    for g in fs.order:
        ins = fs.gates[g][1]
        for k, i in enumerate(ins):
            x1, y1 = pos[i][0] + W, pos[i][1] + H / 2
            x2, y2 = pos[g][0], pos[g][1] + H * (k + 1) / (len(ins) + 1)
            s.append(f'<path class="wire{" hot" if i in hot else ""}" d="M{x1} {y1} C{x1+42} {y1} {x2-42} {y2} {x2} {y2}"/>')
    for n, (a, b) in pos.items():
        t = fs.gates[n][0] if n in fs.gates else "input"
        cls = "box " + ((colour or {}).get(n) or ("gate" if n in fs.gates else "in"))
        out = ' <tspan class="out">output</tspan>' if n in fs.outset else ""
        s.append(f'<g><rect class="{cls}" x="{a}" y="{b}" width="{W}" height="{H}" rx="6"/>'
                 f'<text x="{a+8}" y="{b+16}" class="nm">{esc(n)}</text><text x="{a+8}" y="{b+31}" class="ty">{t}{out}</text>'
                 f'<text x="{a+W+4}" y="{b+H/2-5}" class="val" data-n="{esc(n)}"></text></g>')
    w, h = 12 + (max(lvl.values()) + 1) * DX, 34 + tall * DY
    return f'<svg viewBox="0 0 {w} {h}" style="max-width:{w}px" role="img" aria-label="circuit diagram">{"".join(s)}</svg>'


def panel(kind, title, note, path, x=(), show=None, hot=(), colour=None, **kw):
    fs, pats, faults, und = analyse(path, x, **kw)
    pid, P = f"p{len(panels)}", range(len(pats))
    ch = lambda v, p: "1" if v[0] >> p & 1 else "0" if v[1] >> p & 1 else "X"
    nets = list(fs.inputs) + fs.order
    data = dict(nets=nets, pats=[" ".join(f"{i}={'X' if i in x else b}" for i, b in zip(fs.inputs, p)) for p in pats],
                good=["".join(ch(fs.val[n], p) for n in nets) for p in P], outs=list(dict.fromkeys(fs.outputs)), faults=[])
    for f in faults:
        v, d = faulty_values(fs, f), detected(fs, f)
        data["faults"].append(dict(name=fname(fs, f), bad=["".join(ch(v[n], p) for n in nets) for p in P], det=[d >> p & 1 for p in P]))
    data["start"] = faults.index(show[0]) + 1 if show else 0
    data["startp"] = show[1] if show and len(show) > 1 else next((p for p in P if show and detected(fs, show[0]) >> p & 1), 0)
    panels[pid] = data
    n, k = len(faults), len(faults) - len(und)
    body = (f'<div class="pick"><label>Input pattern <select class="pat"></select></label>'
            f'<label>Fault <select class="flt"></select></label></div>{draw(fs, hot, colour)}<p class="say"></p>'
            f'<p class="sum"><b>{k} of {n} faults detected, {pct(k, n)}</b>, over {len(pats)} patterns</p>')
    return card(kind, title, note, body, pid), k, n, und, fs


def card(kind, title, note, body, pid=""):
    tag = dict(wrong="✗ Wrong", right="✓ Right", info="Start here")[kind]
    return f'<section class="card {kind}" {"data-p=" + pid if pid else ""}><h3><span class="tag">{tag}</span> {title}</h3><p>{note}</p>{body}</section>'


def table(head, rows):
    return ('<div class="scroll"><table><tr>' + "".join(f"<th>{h}</th>" for h in head) + "</tr>" +
            "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table></div>")


def step(title, why, cards, lesson, code, result):
    steps.append((title, why, cards, lesson, code))
    print(f"\nStep {len(steps)}: {title}\n  {result}", flush=True)


def need(ok, what):
    if not ok: sys.exit(f"\nCHECK FAILED: {what}")


mark = lambda ok: "✓ detected" if ok else "✗ missed"

# ---------------------------------------------------------------- 1. the split
FULL = """INPUT(a)
INPUT(b)
INPUT(d)
INPUT(c)
INPUT(e)
OUTPUT(y)
OUTPUT(w)
OUTPUT(z)
n1 = AND(a, b)
n2 = OR(n1, c)
n3 = NOT(n2)
k0 = NOT(e)
z = AND(n2, e)
m = AND(n3, d)
y = OR(m, a)
p = AND(k0, b)
w = OR(p, d)
"""
full = save("1_full.bench", FULL)
top = {"n2", "n3", "k0", "z"}
fi, fo, fg = parse_bench(full)
part = save("1_split.die", "\n".join("1" if g in top else "0" for g in fg) + "\n")
die = read_partition(part, fg, fi)
D = Die(fi, fo, fg, die, 0)
need(D.cut_in == ["k0", "n3"] and D.cut_out == ["n1"], "the split should give k0, n3 inbound and n1 outbound")
col = {n: ("die1" if die[n] == 1 else "die0") for n in list(fi) + list(fg)}
c1, k1, t1, _, _ = panel("info", "The whole chip",
    "Blue boxes are on die 0 and orange boxes are on die 1. Thick wires carry the signals that cross the bond.", full,
    hot={"k0", "n3", "n1"}, colour=col, show=(("n3", 0),))
step("Split the circuit across two dies",
     "Before bonding, only one die is on the tester. The other half of the circuit does not exist yet.", [c1],
     "On die 0, <b>k0</b> and <b>n3</b> arrive from the missing die, so nothing drives them. <b>n1</b> leaves for the missing "
     "die, so nobody can see it. The next steps test die 0 alone.",
     "reuse_exp.py: read_partition, Die", f"die 0 receives {D.cut_in}, sends {D.cut_out}; whole chip {k1}/{t1} faults detected")

# ---------------------------------------------------------------- 2. floating inputs
sites = list(D.gates) + list(D.pis)
tied = save("2_wrong_tied.bench", build_die(fi, fo, fg, die, 0, "none", 1, random.Random(1))[0])
need("n3 = vdd" in open(tied).read(), "the old model should tie n3 to 1")


def die0(name, ctl, obs):
    text, _ = build_netlist(D, ctl, obs)
    free = [s for s in D.cut_in if s not in ctl]
    return save(name, "".join(f"INPUT({s})\n" for s in free) + text), free


none, free = die0("2_right_x.bench", {}, {})
demo = ("d", 0)
fsw, _, fw, uw = analyse(tied, sites=sites, branch=list(D.gates))
fsr, _, fr, ur = analyse(none, free, sites=sites, branch=list(D.gates))
need(set(fw) == set(fr), "both models must count the same faults")
need(list(fsw.inputs) == [i for i in fsr.inputs if i not in free], "both sides must list patterns in the same order")
opt = [f for f in fw if f not in uw and f in ur]
need(opt, "tying inputs should detect faults that X does not")
f0 = next((f for f in opt if len(f) == 3), opt[0]); p0 = next(p for p in range(2 ** len(fsw.inputs)) if detected(fsw, f0) >> p & 1)
cw, kw, n2, _, _ = panel("wrong", "Pretend the missing wires are 0 or 1",
    "The first model (<code>results.md</code>) tied k0 to 0 and n3 to 1. A real floating wire does not behave like that.",
    tied, show=(f0, p0), sites=sites, branch=list(D.gates))
cr, kr, _, _, _ = panel("right", "Treat them as unknown (X)",
    "A fault only counts as detected if a known output changes, whatever the floating wires do. It opens on the same "
    "fault and pattern as the left side.", none, x=free, show=(f0, p0), hot=set(free), sites=sites, branch=list(D.gates))
need(kw > kr, "the tied model should look better than X")
step("Model the floating inputs", "A wire driven by the missing die has no defined value.", [cw, cr],
     f"Tying the wires claims {kw - kr} detections that a real test cannot rely on, such as <b>{esc(fname(fsw, f0))}</b>.",
     "prebond_exp.py: build_die (old); fsim.py (new)", f"wrong {kw}/{n2}, right {kr}/{n2}; only claimed by the wrong model: {[fname(fsw, f) for f in opt]}")

# ---------------------------------------------------------------- 3. control and observe
ctl = {s: f"__wc{k}" for k, s in enumerate(D.cut_in)}; obs = {"n1": "__wc0"}
rows, res = [], {}
for nm, c, o in (("Nothing", {}, {}), ("Control only", ctl, {}), ("Observe only", {}, obs), ("Control and observe", ctl, obs)):
    pth, fr_ = die0(f"3_{nm.lower().replace(' ', '_')}.bench", c, o)
    _, _, fl, u = analyse(pth, fr_, sites=sites, branch=list(D.gates)); res[nm] = (pth, fr_, fl, u)
    rows.append((nm, f"{len(fl) - len(u)} of {len(fl)}", pct(len(fl) - len(u), len(fl))))
cov = {k: len(v[2]) - len(v[3]) for k, v in res.items()}
need(cov["Control and observe"] > max(cov["Control only"], cov["Observe only"]) and cov["Control only"] > cov["Nothing"], "both sides should be needed")
p, x_, _, _ = res["Control only"]
c3a, *_ = panel("wrong", "Only control the incoming signals",
    "New inputs <code>__ci0</code> and <code>__ci1</code> replace k0 and n3. But n1 still goes nowhere, so its faults stay hidden.",
    p, x=x_, show=(("n1", 0), 0), sites=sites, branch=list(D.gates))
p, x_, _, _ = res["Control and observe"]
c3b, *_ = panel("right", "Control the incoming signals and observe the outgoing one",
    "The new output <code>__co0</code> reads n1.", p, x=x_, show=(("n1", 0),), hot={"n1"}, sites=sites, branch=list(D.gates))
step("Add test cells", "Each incoming signal needs a value from us. Each outgoing signal needs somewhere to be seen.", [c3a, c3b],
     "Neither side is enough alone:" + table(("Test cells", "Faults detected", "Coverage"), rows), "reuse_exp.py: build_netlist",
     "; ".join(f"{r[0]} {r[2]}" for r in rows))

# ---------------------------------------------------------------- 4. sharing
SH = """INPUT(u)
OUTPUT(t)
OUTPUT(r)
s1 = BUFF(u)
s2 = NOT(u)
s3 = BUFF(u)
t = XOR(s1, s2)
r = NOT(s3)
"""
shp = save("4_full.bench", SH); si, so, sg = parse_bench(shp)
sd = read_partition(save("4_split.die", "1\n1\n1\n0\n0\n"), sg, si); S = Die(si, so, sg, sd, 0)
cones = S.fanout_cones(S.cut_in); hit = lambda a, b: bool(cones[a] & cones[b])
need(S.cut_in == ["s1", "s2", "s3"] and hit("s1", "s2") and not hit("s1", "s3"), "s1 and s2 should overlap; s1 and s3 should not")
for seed in range(20):
    got, _, _ = assign(S.cut_in, cones, [], {}, "wcm", 4, 1.0, random.Random(seed))
    need(got["s1"] != got["s2"], "the real sharing code must never pair s1 and s2")


def shared(name, c): return save(name, build_netlist(S, c, {})[0])


ssites = list(S.gates)
bad = shared("4_wrong_overlap.bench", {"s1": "__wc0", "s2": "__wc0", "s3": "__wc1"})
good = shared("4_right_disjoint.bench", {"s1": "__wc0", "s3": "__wc0", "s2": "__wc1"})
c4a, ka, n4, ub, fsb = panel("wrong", "s1 and s2 share a cell, but both feed t",
    "Both sides of the XOR always get the same value, so <b>t</b> is always 0.", bad, show=(("t", 0), 0), hot={"__ci0"}, sites=ssites, branch=[])
c4b, kb, _, _, _ = panel("right", "s1 and s3 share a cell, and their logic never meets",
    "This uses the same number of cells, but t can now be 0 or 1.", good, show=(("t", 0),), hot={"__ci0"}, sites=ssites, branch=[])
need(("t", 0) in ub and ka < kb, "overlapping sharing should lose t stuck at 0")
step("Share test cells", "One cell per signal costs too much area, so several signals share one. Which ones may share?", [c4a, c4b],
     "Signals may share a cell only if the logic they feed never meets. Our sharing code (<code>assign</code>, method "
     "<code>wcm</code>) gave s1 and s2 separate cells in all 20 random orders tried here.", "reuse_exp.py: Die.fanout_cones, assign",
     f"overlapping {ka}/{n4}, separate {kb}/{n4}; lost: {[fname(fsb, f) for f in ub]}")

# ---------------------------------------------------------------- 5. Q and QN, with the real converters
LIB = """library (demo) {
  cell (DFF_X1) {
    ff ("IQ" , "IQN") { next_state : "D"; clocked_on : "CK"; }
    pin (D) { direction : input; }
    pin (CK) { direction : input; clock : true; }
    pin (Q) { direction : output; function : "IQ"; }
    pin (QN) { direction : output; function : "IQN"; }
  }
  cell (AND2_X1) {
    pin (A1) { direction : input; }
    pin (A2) { direction : input; }
    pin (ZN) { direction : output; function : "(A1 & A2)"; }
  }
}
"""
DEF = """DESIGN demo ;
COMPONENTS 2 ;
  - ff1 DFF_X1_bottom
    + PLACED ( 0 0 ) N ;
  - g1 AND2_X1_bottom
    + PLACED ( 1000 0 ) N ;
END COMPONENTS
NETS 5 ;
- din ( PIN din ) ( ff1 D ) + USE SIGNAL ;
- clk ( PIN clk ) ( ff1 CK ) + USE SIGNAL ;
- q ( ff1 Q ) ( g1 A1 ) + USE SIGNAL ;
- qn ( ff1 QN ) ( g1 A2 ) + USE SIGNAL ;
- out ( PIN out ) ( g1 ZN ) + USE SIGNAL ;
END NETS
"""
lib, dfn = save("5_demo.lib", LIB), save("5_demo.def", DEF)
git = lambda *a: subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True)
fix = git("log", "-1", "--format=%H", "--grep=Fix Q/QN modelling in the converter").stdout.strip()
old = git("show", fix + "^:exp/def2bench.py") if fix else None
need(old is not None and old.returncode == 0, "could not find the old converter in git history (use a full clone)")
oldp = save("5_old_def2bench.py", old.stdout); conv = {}
for nm, script in (("5_wrong_q_qn", oldp), ("5_right_q_qn", os.path.join(EXP, "def2bench.py"))):
    r = subprocess.run([sys.executable, "-I", script, dfn, lib, os.path.join(OUT, nm)], capture_output=True, text=True)
    need(r.returncode == 0, f"converter failed: {r.stderr[-400:]}"); conv[nm] = os.path.join(OUT, nm + ".bench")
wi, wo, wg = parse_bench(conv["5_wrong_q_qn"]); ri, ro, rg = parse_bench(conv["5_right_q_qn"])
need("qn" in wi and "qn" not in ri and rg["qn"] == ("NOT", ["q"]), "old: QN is a free input; new: QN = NOT(Q)")
c5a, kq1, nq1, uq1, _ = panel("wrong", "Q and QN as two separate inputs",
    "This is what the old converter really produced. The tester can set q = 1 and qn = 1 together, which no flip-flop can do.",
    conv["5_wrong_q_qn"], show=(("out", 0),), hot={"q", "qn"})
c5b, kq2, nq2, uq2, _ = panel("right", "QN is always NOT(Q)",
    "This is what the fixed converter produces. <b>out</b> is always 0, so out stuck at 0 cannot be detected.",
    conv["5_right_q_qn"], show=(("out", 0), 0), hot={"q", "qn"})
need(("out", 0) not in uq1 and ("out", 0) in uq2, "out stuck at 0 should only look testable in the wrong model")
step("Convert a real layout (the Q/QN bug)",
     "A tiny one-flip-flop layout goes through both versions of <code>def2bench.py</code>. The old one comes from git history.", [c5a, c5b],
     "The old converter made up patterns that real hardware cannot apply. This made every earlier ibex, aes and bp_quad "
     "coverage result invalid. The two fault counts differ because the netlists differ, so compare <b>out stuck at 0</b>, "
     "not the percentages.", f"def2bench.py (fixed in commit {fix[:7]})",
     f"out stuck at 0: wrong model says {mark(('out', 0) not in uq1)}, right model says {mark(('out', 0) not in uq2)}")

# ---------------------------------------------------------------- 6. what to leave out
_, _, F, un = res["Nothing"]; uf = res["Control and observe"][3]; n6 = len(F); d6 = n6 - len(un)
need(set(F) == set(res["Control and observe"][2]), "the same faults must be counted")
rest = [f for f in F if f not in uf]; ok6 = sum(f not in un for f in rest)
need(d6 == len([f for f in F if f not in un]) and ok6 < len(rest), "the sound measure must be able to fail")
c6a = card("wrong", "Leave out every fault that cannot be detected", "Here we tried every pattern, so every missed fault really is "
    "undetectable on this die. Leaving them all out always gives 100 %.", table(("Die 0 with no test cells", ""),
    (("Faults", n6), ("Detected", d6), ("Left out as undetectable", len(un)), ("<b>Score</b>", f"<b>{d6} of {d6}, 100.0 %</b>"))))
c6b = card("right", "Leave out only what a full set of test cells also misses", "Faults lost because of the split still count as misses, "
    "so a bad design gets a bad score.", table(("Die 0 with no test cells", ""),
    (("Faults", n6), ("Also missed with a cell on every crossing signal", len(uf)), ("Faults that count", len(rest)),
     ("<b>Score</b>", f"<b>{ok6} of {len(rest)}, {pct(ok6, len(rest))}</b>"))))
step("Score the result", "This is the mistake behind the withdrawn claim of 100 % test coverage. Die 0 has <b>no test cells at all</b> here.",
     [c6a, c6b], "If a score cannot fail, it proves nothing. Always try it on something that should fail.", "testcov.py",
     f"same die with no test cells: wrong score 100.0 %, right score {pct(ok6, len(rest))}")

# ---------------------------------------------------------------- 7 and 8. Quaigh bugs
def quaigh(binary, path, tag, *extra):
    out = os.path.join(OUT, f"{tag}.test")
    if os.path.exists(out): os.remove(out)        # never grade a file left by an earlier run
    r = subprocess.run([binary, "atpg", path, "-o", out, *extra], capture_output=True, text=True)
    need(r.returncode == 0 and os.path.exists(out), f"{binary} failed: {r.stderr[-300:]}")
    said = next(l for l in r.stdout.splitlines() if l.startswith("Kept")).split("detecting ")[1]
    return said, read_patterns(out, len(parse_bench(path)[0]))


if all(b and os.access(b, os.X_OK) for b in (A.stock, A.fixed)):
    xp = save("7_xor.bench", "INPUT(a)\nINPUT(b)\nINPUT(c)\nINPUT(d)\nOUTPUT(z)\nx = AND(a, b)\ny = OR(c, d)\nz = XOR(x, y)\n")
    r7 = {}
    for nm, b in (("stock", A.stock), ("fixed", A.fixed)):
        said, ps = quaigh(b, xp, f"7_{nm}"); r7[nm] = (said, ps, *analyse(xp, pats=ps))
    ws, wp, wf, _, wF, wu = r7["stock"]; rs, rp, rf, _, rF, ru = r7["fixed"]
    need("100.00%" in ws and wu and not ru, "original Quaigh should report 100 % and still miss faults; the fixed one should not")
    c7a, k7a, n7, _, _ = panel("wrong", "Original Quaigh", f"Quaigh reports <b>{esc(ws)}</b>. Our separate simulator checks its "
        f"{len(wp)} patterns and finds missed faults.", xp, pats=wp, show=(sorted(wu, key=str)[0], 0))
    c7b, k7b, _, _, _ = panel("right", "Fixed Quaigh", f"Quaigh reports <b>{esc(rs)}</b>, and all faults are detected by its {len(rp)} patterns.",
        xp, pats=rp, show=(sorted(wu, key=str)[0],))
    step("Generate patterns (the XOR bug)", "Quaigh skips faults it thinks other tests cover. For XOR gates, that was wrong.", [c7a, c7b],
         table(("Fault", "Original", "Fixed"), [(esc(fname(wf, f)), mark(f not in wu), mark(f not in ru)) for f in wF]) +
         "Never trust a tool's own score without checking it another way. On ibex and aes this bug cost at most 0.08 points.",
         "tools/quaigh: src/sim/fault.rs", f"original reports {ws} but detects {k7a}/{n7}; fixed detects {k7b}/{n7}")

    N = 120
    ands = save("8_wide_and.bench", "".join(f"INPUT(i{k})\n" for k in range(N)) + "OUTPUT(z)\nz = AND(" + ", ".join(f"i{k}" for k in range(N)) + ")\n")
    rows, worst, fixed_ok, lost = [], False, True, 0
    for seed in range(1, 6):
        r = []
        for nm, b in (("stock", A.stock), ("fixed", A.fixed)):
            said, ps = quaigh(b, ands, f"8_{nm}", "--seed", str(seed)); r.append((said.split(" faults")[0], "1" * N in ps))
        lost += not r[0][1]; worst |= not r[0][1]; fixed_ok &= r[1][1] and len(set(r[1][0].split("/"))) == 1
        rows.append((seed, r[0][0], mark(r[0][1]), r[1][0], mark(r[1][1])))
    need(worst and fixed_ok, "original Quaigh should lose the needed pattern for some seed; the fixed one never should")
    c8a = card("wrong", "Original Quaigh", "The solver finds the one pattern needed, but Quaigh replaces it with all zeros and keeps only random variations of it.",
        table(("Random seed", "Faults detected", "z stuck at 0"), [(r[0], r[1], r[2]) for r in rows]))
    c8b = card("right", "Fixed Quaigh", "The solver's pattern is always kept, so every seed finds every fault.",
        table(("Random seed", "Faults detected", "z stuck at 0"), [(r[0], r[3], r[4]) for r in rows]))
    step("Keep the solver's pattern (the lost-pattern bug)", f"To detect z stuck at 0 on a {N}-input AND gate, all {N} inputs must be 1. Only one pattern works.",
         [c8a, c8b], "If changing only the random seed changes which testable faults are found, something is being lost. That is how we found this bug.",
         "tools/quaigh: src/atpg.rs, add_random_patterns_from", f"original Quaigh lost the needed pattern on {lost} of 5 seeds; fixed Quaigh on 0 of 5")
else:
    print("\nSteps 7 and 8 skipped: Quaigh is not built (run ./run.sh without --no-build)")

# ---------------------------------------------------------------- optional: a real die
if A.real:
    new, oldd = os.path.join(EXP, "o3d_data", "ibex"), os.path.join(EXP, "invalid_qn_model", "o3d_data", "ibex")
    need(all(os.path.exists(b + e) for b in (new, oldd) for e in (".bench", ".die")), "--real needs exp/o3d_data/ibex.* and exp/invalid_qn_model/o3d_data/ibex.*")
    need(A.fixed and os.access(A.fixed, os.X_OK), "--real needs the fixed Quaigh")
    link = os.path.join(OUT, "bin"); os.makedirs(link, exist_ok=True); q = os.path.join(link, "quaigh")
    if os.path.lexists(q): os.remove(q)
    os.symlink(A.fixed, q); R = {}
    for nm, b in (("wrong", oldd), ("right", new)):
        print(f"\nreal die: ibex die 1, {nm} netlist (about a minute)...", flush=True)
        r = subprocess.run([sys.executable, "-I", os.path.join(EXP, "unused.py"), "small", b + ".bench", b + ".die", "1"], cwd=OUT,
                           env=dict(os.environ, PATH=link + ":" + os.environ["PATH"]), capture_output=True, text=True)
        need(r.returncode == 0, r.stderr[-400:]); R[nm] = json.loads(r.stdout.splitlines()[-1])
    need(R["wrong"]["design_inputs"] > R["right"]["design_inputs"], "the old netlist should have more inputs")
    def rt(r): return table(("ibex die 1", ""), (("Inputs the tester may set", f"{r['design_inputs']:,}"), ("Faults", f"{r['faults']:,}"),
                  ("Fault coverage", f"{r['fault_cov']:.2f} %"), ("Without unused logic", f"{r['cov_used']:.2f} %")))
    step("A real die", "ibex die 1 from Open3DBench, with a test cell on every crossing signal, up to 4 signals per cell, and the fixed Quaigh.",
         [card("wrong", "Old converter", "Q and QN are independent.", rt(R["wrong"])), card("right", "Fixed converter", "QN = NOT(Q).", rt(R["right"]))],
         "Both columns use the fixed Quaigh, so only the converter differs. The fault lists differ too, so this shows the bug's "
         "overall effect and not a fault-by-fault comparison.", "unused.py", f"wrong {R['wrong']['fault_cov']} %, right {R['right']['fault_cov']} % fault coverage")

# ---------------------------------------------------------------- page
CSS = """:root{color-scheme:light dark;--bg:light-dark(#fff,#15181d);--fg:light-dark(#1b1f24,#e6e8eb);--mut:light-dark(#59636e,#9aa4b0);
--line:light-dark(#d0d7de,#363d47);--box:light-dark(#f6f8fa,#1e232a);--bad:light-dark(#b42318,#ff8a7a);--ok:light-dark(#11703c,#5fd08d);
--d0:light-dark(#dbe9ff,#1d3556);--d1:light-dark(#ffe6cc,#53371a);--hot:light-dark(#8250df,#bd93f9)}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.55 system-ui,sans-serif}
main{max-width:1240px;margin:auto;padding:20px 16px 60px}h1{margin:.2em 0}h2{margin:.2em 0}h3{margin:0 0 6px;font-size:1.02rem}
nav{position:sticky;top:0;z-index:1;background:var(--bg);border-bottom:1px solid var(--line);padding:8px 0;display:flex;gap:6px;flex-wrap:wrap}
button,select{font:inherit;color:inherit;background:var(--box);border:1px solid var(--line);border-radius:6px;padding:4px 10px;max-width:100%}
button{cursor:pointer}button[aria-current=step]{background:var(--fg);color:var(--bg)}button:disabled{opacity:.4}
.step[hidden]{display:none}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,500px),1fr));gap:16px;margin:16px 0}
.card{border:1px solid var(--line);border-top:4px solid var(--mut);border-radius:8px;padding:14px;min-width:0}
.wrong{border-top-color:var(--bad)}.right{border-top-color:var(--ok)}.wrong .tag{color:var(--bad)}.right .tag{color:var(--ok)}.tag{margin-right:4px}
.pick{display:flex;gap:10px;flex-wrap:wrap}.pick label{color:var(--mut);font-size:.85rem;display:grid;gap:2px;min-width:0}
svg{width:100%;height:auto;margin-top:8px}.wire{fill:none;stroke:var(--mut);stroke-width:1.4}.wire.hot{stroke:var(--hot);stroke-width:3.5}
.box{fill:var(--box);stroke:var(--line)}.box.in{stroke-dasharray:4 3}.die0{fill:var(--d0)}.die1{fill:var(--d1)}
svg text{fill:var(--fg);font:12px ui-monospace,monospace}svg .nm{font-weight:700}svg .ty{fill:var(--mut);font-size:10.5px}svg .out{fill:var(--ok)}
svg .val{font-weight:700;font-size:14px}svg .val.x{fill:var(--mut)}svg .val.diff{fill:var(--bad)}.say{min-height:3.1em;margin:6px 0}.sum{margin:0}
.lesson{border-left:4px solid var(--hot);padding:2px 12px}.scroll{overflow-x:auto}table{border-collapse:collapse;margin:8px 0}
td,th{border:1px solid var(--line);padding:4px 10px;text-align:left}code{font-size:.9em;overflow-wrap:anywhere}.mut{color:var(--mut)}"""
JS = """const P=JSON.parse(document.getElementById('data').textContent);
document.querySelectorAll('[data-p]').forEach(c=>{const d=P[c.dataset.p],pt=c.querySelector('.pat'),fl=c.querySelector('.flt');
 d.pats.forEach((p,i)=>pt.add(new Option(p,i)));fl.add(new Option('no fault',0));
 d.faults.forEach((f,i)=>fl.add(new Option((f.det.some(x=>x)?'\\u2713 ':'\\u2717 ')+f.name,i+1)));pt.value=d.startp;fl.value=d.start;
 const draw=()=>{const p=+pt.value,k=+fl.value,f=k?d.faults[k-1]:null,g=d.good[p],b=f?f.bad[p]:g;
  c.querySelectorAll('.val').forEach(t=>{const i=d.nets.indexOf(t.dataset.n),a=g[i],z=b[i],diff=a!==z;
   t.textContent=diff?a+'\\u2192'+z:a;t.setAttribute('class','val'+(diff?' diff':a==='X'?' x':''))});
  const s=c.querySelector('.say');if(!f){s.textContent='Values on every wire without a fault. X means unknown.';return}
  const n=f.det.filter(x=>x).length,u=d.outs.some(o=>{const i=d.nets.indexOf(o);return g[i]!==b[i]});
  s.textContent=(f.det[p]?'\\u2713 Detected: an output changes between known 0 and 1.':'\\u2717 Not detected by this pattern: '+(u?'an output changes only to or from X, so the tester cannot rely on it.':'no output changes.'))
   +' '+(n?n+' of '+d.pats.length+' patterns detect this fault.':'None of these patterns detects this fault.')+' good\\u2192faulty values are shown where they differ.'};
 pt.onchange=fl.onchange=draw;draw()});
const S=[...document.querySelectorAll('.step')],B=[...document.querySelectorAll('nav [data-s]')],pv=document.getElementById('prev'),nx=document.getElementById('next');let cur=0;
function go(i,push=true){cur=Math.max(0,Math.min(S.length-1,i));S.forEach((s,k)=>s.hidden=k!==cur);B.forEach((b,k)=>k===cur?b.setAttribute('aria-current','step'):b.removeAttribute('aria-current'));
 pv.disabled=cur===0;nx.disabled=cur===S.length-1;if(push){history.replaceState(null,'','#'+(cur+1));scrollTo(0,0)}}
B.forEach((b,k)=>b.onclick=()=>go(k));pv.onclick=()=>go(cur-1);nx.onclick=()=>go(cur+1);
document.addEventListener('keydown',e=>{if(e.target.matches('select,input'))return;if(e.key==='ArrowRight')go(cur+1);if(e.key==='ArrowLeft')go(cur-1)});
go((parseInt(location.hash.slice(1))||1)-1,false);"""
nav = "".join(f'<button data-s="{k}" title="{esc(s[0])}">{k + 1}</button>' for k, s in enumerate(steps))
body = "".join(f'<article class="step" {"hidden" if k else ""}><h2>Step {k + 1}: {t}</h2><p>{w}</p><div class="cards">{"".join(c)}</div>'
               f'<div class="lesson">{l}</div><p class="mut">Code: <code>{esc(code)}</code></p></article>' for k, (t, w, c, l, code) in enumerate(steps))
data = json.dumps(panels).replace("<", "\\u003c")
with open(os.path.join(OUT, "index.html"), "w") as f:
    f.write(f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>Pre-bond test walkthrough</title><style>{CSS}</style></head><body><main><h1>Pre-bond test, step by step</h1>'
            '<p class="mut">Every number on this page was computed when you ran the script. Choose a pattern and a fault to see the values on each wire. '
            'Use the buttons or the left and right arrow keys to move between steps.</p>'
            f'<nav><button id="prev">Back</button>{nav}<button id="next">Next</button></nav>{body}</main>'
            f'<script type="application/json" id="data">{data}</script><script>{JS}</script></body></html>')
print(f"\nAll checks passed. Open {os.path.join(OUT, 'index.html')}")
