#!/usr/bin/env bash
# Transition-fault (launch-on-capture) coverage, undivided vs pre-bond die 0. Run in the Nix shell from exp/.
set -u
cd "$(dirname "$0")"
B=../benchmarks/I99T/i99t
mkdir -p tf_res
for b in b20 b22 b17; do
  python3 -I tf_exp.py $B/$b/${b}_C.bench $B/$b/$b.bench --part file:parts/${b}_k1024.txt \
    --workdir w_tf/$b > tf_res/$b.jsonl 2> tf_res/$b.err &
done
wait
touch tf_res/done.flag
