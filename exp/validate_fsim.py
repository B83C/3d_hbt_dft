import sys, os, subprocess, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prebond_exp import parse_bench
from fsim import FaultSim, read_patterns
p = sys.argv[1]
r = subprocess.run(["quaigh", "atpg", p, "-o", "/tmp/v.test"], capture_output=True, text=True)
q = re.findall(r"Kept \d+ patterns, detecting (\d+)/(\d+) faults \(([\d.]+)% coverage\)", r.stdout + r.stderr)[-1]
i, o, g = parse_bench(p)
pats = read_patterns("/tmp/v.test", len(i))
fs = FaultSim(i, o, g); fs.good(pats, [])
d, t = fs.coverage(list(g) + list(i), list(g))
print(f"quaigh {q[2]}% of {q[1]} collapsed faults; fsim stem+branch faults {100*d/t:.2f}% of {t}; patterns {len(pats)}")
import random
bad = [''.join(random.Random(1).sample(s, len(s))) for s in pats]
fs.good(bad, []); d2, _ = fs.coverage(list(g) + list(i), list(g))
print(f"same patterns with bits shuffled: {100*d2/t:.2f}%")
