"""Regrade a finished scale.py run from its saved patterns, without running ATPG again.

usage: regrade.py <workdir> [jobs]

Each group's patterns (g*.bench.test) are graded on the sampled faults of that group with the current
fsim.py, and the result is compared with the run's undetected.json. Written to check the fix of the
branch-fault activation test in FaultSim.detects_branch (which only ever hid detections).
Writes undetected_regraded.json; prints one JSON line: sampled, undetected before and after, coverage before and after.
"""
import glob, json, multiprocessing, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prebond_exp import parse_bench  # noqa: E402
from fsim import FaultSim, read_patterns  # noqa: E402


def grade(job):
    path, faults = job
    si, so, sg = parse_bench(path)
    names = set(sg) | set(si)
    mine = [f for f in faults if f[0] in names]
    if not mine or not os.path.exists(path + ".test"):
        return set()
    pats = read_patterns(path + ".test", len(si))
    fs = FaultSim(si, so, sg)
    fs.good(pats, [])  # scale.py leaves no input floating: assign_sparse gives every inbound net a cell
    return {f for f in mine if (fs.detects(f[0], f[1]) if len(f) == 2 else fs.detects_branch(*f))}


def main():
    w = sys.argv[1]
    jobs_n = int(sys.argv[2]) if len(sys.argv) > 2 else 8
    sample = [tuple(f) for f in json.load(open(os.path.join(w, "sample.json")))]
    und = {tuple(f) for f in json.load(open(os.path.join(w, "undetected.json")))}
    groups = sorted(glob.glob(os.path.join(w, "g*.bench")), key=lambda p: int(re.search(r"g(\d+)\.bench$", p).group(1)))
    # only the faults still missed can change; detected ones stay detected
    todo = sorted(und, key=str)
    det = set()
    with multiprocessing.get_context("spawn").Pool(jobs_n) as pool:
        for d in pool.imap_unordered(grade, [(g, todo) for g in groups]):
            det |= d
    n = len(sample)
    after = len(und - det)
    with open(os.path.join(w, "undetected_regraded.json"), "w") as f:
        json.dump(sorted(und - det, key=str), f)
    print(json.dumps(dict(workdir=w, sampled=n, undetected_before=len(und), undetected_after=after,
                          cov_before=round(100 * (n - len(und)) / n, 2), cov_after=round(100 * (n - after) / n, 2))))


if __name__ == "__main__":
    main()
