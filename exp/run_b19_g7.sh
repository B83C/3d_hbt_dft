#!/usr/bin/env bash
# b19 large-design coverage on g7 (system python, cargo-installed quaigh). Run from exp/.
set -u
cd "$(dirname "$0")"
export PATH=~/.cargo/bin:$PATH
mkdir -p big_res
python3 -I partial_exp.py ../benchmarks/I99T/i99t/b19/b19_C.bench --part file:parts/b19_k4096.txt \
  --select cone --pairs 1:1,1:0.75 --workdir w_big/b19 > big_res/b19.jsonl 2> big_res/b19.err
python3 -c "import resource;print(\"children maxrss_kB\", resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)" >> big_res/b19.err
touch big_res/b19.done
