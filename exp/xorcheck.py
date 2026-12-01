#!/usr/bin/env python3
"""Effect of Quaigh's XOR fault skipping: generate patterns for the same netlist with the default
fault list and with --with-redundant-faults (nothing skipped), then grade both with fsim.py on
every stem and fanout-branch fault, plus every XOR input pin. usage: xorcheck.py <bench>..."""
import json, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prebond_exp import parse_bench
from fsim import FaultSim, read_patterns
tmp = os.environ.get("TMPDIR", ".")
for b in sys.argv[1:]:
    i, o, g = parse_bench(b)
    xor = [n for n, (t, _) in g.items() if t in ("XOR", "XNOR")]
    res, und = dict(bench=os.path.basename(b), gates=len(g), xor_gates=len(xor)), {}
    for tag, extra in (("default", []), ("no_skip", ["--with-redundant-faults"])):
        out = f"{tmp}/xc_{os.getpid()}.test"
        if os.path.exists(out): os.remove(out)
        t0 = time.time()
        r = subprocess.run(["quaigh", "atpg", b, "-o", out] + extra, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr[-300:]
        kept = [l for l in r.stdout.splitlines() if l.startswith("Kept")][-1]
        fs = FaultSim(i, o, g); p = read_patterns(out, len(i)); fs.good(p, [])
        sites = [n for n in g if g[n][0] not in ("VDD", "GND")] + list(i)
        u = set(fs.undetected(sites, list(g)))
        xp = {(n, k, v) for n in xor for k in range(len(g[n][1])) for v in (0, 1) if not fs.detects_branch(n, k, v)}
        tot = 2 * len(sites) + sum(2 for n in g for x in g[n][1] if len(fs.users[x]) > 1)
        und[tag] = (u, xp); os.remove(out)
        res[tag] = dict(quaigh=kept.split("detecting ")[1], patterns=len(p), fsim_cov=round(100 * (1 - len(u) / tot), 3),
                        fsim_missed=len(u), xor_pin_faults_missed=len(xp), t_s=round(time.time() - t0))
    (a, ax), (c, cx) = und["default"], und["no_skip"]
    res.update(faults=tot, missed_only_by_default=len(a - c), missed_only_by_no_skip=len(c - a),
               xor_pins_missed_only_by_default=len(ax - cx))
    print(json.dumps(res), flush=True)
