"""Whole-design at-speed sample: N random sites (gates and inputs that drive something), seed 1.
usage: gran_sites.py bench N out.json"""
import json, random, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prebond_exp import parse_bench
i, o, g = parse_bench(sys.argv[1]); used = {x for _, ins in g.values() for x in ins}
pool = sorted(set(g) | {x for x in i if x in used})
json.dump(sorted(random.Random(1).sample(pool, min(int(sys.argv[2]), len(pool)))), open(sys.argv[3], "w"))
