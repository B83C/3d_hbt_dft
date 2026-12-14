"""Corrected at-speed table: relative coverage against the undivided reference at conflict limit 100,000."""
import json, glob, os, statistics as st
def det(dd):
    g = glob.glob(dd + "/*.sites.json")
    return {tuple(x) for x in json.load(open(g[0]))["detected"]} if g else None
def jl(k):
    try: return json.loads(open(f"tf2_res/{k}.jsonl").read().strip().splitlines()[-1])
    except Exception: return None
rows = []
for dd in sorted(glob.glob("w_tf2/*_full_hi")):
    k = os.path.basename(dd)[:-8]
    f = det(dd)
    if not f: continue
    j = jl(k + "_full_hi"); ab = (j["rise"]["aborted"] + j["fall"]["aborted"]) if j else None
    f10 = det(f"w_tf/{k}_full")
    r = dict(die=k, undiv=round(100 * len(f) / 2000, 1), undiv10k=round(100 * len(f10) / 2000, 1) if f10 else None, aborted=ab)
    for name in ("recipe", "recipe_launch"):
        d = det(f"w_tf2/{k}_{name}")
        if d is not None:
            r[name] = round(100 * len(d & f) / len(f), 1)
    rows.append(r)
print(f"{'die':26s} {'undiv 10k':>9s} {'100k':>6s} {'abort':>5s} {'recipe':>7s} {'+launch':>7s}   (recipe columns: relative %)")
for r in rows:
    print(f"{r['die']:26s} {str(r['undiv10k']):>9s} {r['undiv']:6.1f} {str(r['aborted']):>5s} {str(r.get('recipe')):>7s} {str(r.get('recipe_launch')):>7s}")
for name in ("recipe", "recipe_launch"):
    v = [r[name] for r in rows if name in r]
    print(f"{name:14s}: median {st.median(v):.1f}, min {min(v):.1f}, >= 97: {sum(x >= 97 for x in v)}/{len(v)}, >= 95: {sum(x >= 95 for x in v)}/{len(v)}")
