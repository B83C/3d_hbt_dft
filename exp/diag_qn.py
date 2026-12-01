import collections, random, re, sys
sys.path.insert(0, '.')
from def2bench import parse_liberty
from prebond_exp import parse_bench
from reuse_exp import Die, read_partition, assign
lib = parse_liberty('o3d_data/NangateOpenCellLibrary_typical.lib')
for d in ('ibex', 'aes'):
    text = open(f'o3d_data/{d}.def').read()
    sec = text[text.index("\nCOMPONENTS"):text.index("\nEND COMPONENTS")]
    cell = {i: re.sub(r"_(upper|bottom)$", "", m) for i, m in re.findall(r"-\s+(\S+)\s+(\S+)", sec)}
    pins = collections.defaultdict(dict)
    nsec = text[text.index("\nNETS"):text.index("\nEND NETS")]
    for m in re.finditer(r"\n-\s+(\S+)(.*?);", nsec, re.S):
        net = re.sub(r"_(BOT|TOP)$", "", m.group(1)) if "HBT_" in m.group(2) else m.group(1)
        for i, p in re.findall(r"\(\s*(\S+)\s+(\S+)\s*\)", m.group(2)): pins[i][p] = net
    ii, oo, g = parse_bench(f'o3d_data/{d}.bench')
    used = {x for _, ins in g.values() for x in ins} | set(oo)
    c = collections.Counter(); qn, owner = set(), {}
    for i, base in cell.items():
        if base in lib and lib[base]["seq"]:
            q, n = pins[i].get("Q"), pins[i].get("QN")
            c["flops"] += 1; c["both pins have nets"] += bool(q and n)
            c["both pins drive logic"] += bool(q in used and n in used)
            c["only QN drives logic"] += bool(n in used and q not in used)
            if n: qn.add(n); owner[n] = i
            if q: owner[q] = i
    print(d, dict(c), "| pseudo inputs", len(ii), "of which QN", sum(x in qn for x in ii))
    die = read_partition(f'o3d_data/{d}.die', g, ii)
    for k in (0, 1):
        D = Die(ii, oo, g, die, k); fo = D.fanout_cones(D.cut_in + D.pis)
        ctl, _, _ = assign(D.cut_in, fo, D.pis, fo, 'wcm', 4, 1.0, random.Random(1))
        src = set(ctl.values()); fl = collections.Counter(owner[s] for s in src if s in owner)
        print(f"  die {k}: control sources {len(src)}, QN pins {len(src & qn)}, "
              f"flops used twice (Q and QN as two 'independent' sources) {sum(v > 1 for v in fl.values())}, "
              f"inbound signals driven from a QN {sum(v in qn for v in ctl.values())} of {len(ctl)}")
