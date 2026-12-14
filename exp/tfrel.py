"""Relative transition coverage per die: detected on the die AND in the undivided run / detected undivided."""
import json, glob, os, statistics as st
modes = [("base", ""), ("+ffD", "ffdinject"), ("+ffshare", "ffdinjectshareffonly"), ("upper", "ffdinjectshareffonlylaunch")]
rows = []
for fd in sorted(glob.glob("w_tf/*_full")):
    k = os.path.basename(fd)[:-5]
    fs = glob.glob(fd + "/*.sites.json")
    if not fs: continue
    f = {tuple(x) for x in json.load(open(fs[0]))["detected"]}
    out = {"die": k}
    for name, suf in modes:
        for dd in glob.glob(f"w_tf/{k}_tapbudget*"):
            rest = os.path.basename(dd).split("tapbudget")[1]
            if rest.lstrip("0123456789.") == suf:
                g = glob.glob(dd + "/*.sites.json")
                if g:
                    d = {tuple(x) for x in json.load(open(g[0]))["detected"]}
                    out[name] = (round(100 * len(d & f) / len(f), 1), round(100 * len(d) / 2000, 1))
    rows.append(out)
print(f"{'die':26s} " + " ".join(f"{m:>14s}" for m, _ in modes) + "   (relative / absolute)")
for r in rows:
    print(f"{r['die']:26s} " + " ".join(f"{str(r.get(m, '-')):>14s}" for m, _ in modes))
for m, _ in modes:
    v = [r[m][0] for r in rows if m in r]
    print(f"{m:9s}: relative median {st.median(v):.1f}, min {min(v):.1f}, >= 97: {sum(x >= 97 for x in v)}/{len(v)}, >= 90: {sum(x >= 90 for x in v)}/{len(v)}")
