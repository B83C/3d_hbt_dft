#!/usr/bin/env bash
# Separate control and observation fractions (cone order). Run inside the Nix shell from exp/.
set -u
cd "$(dirname "$0")"
mkdir -p partial_res2
PAIRS="1:0,1:0.25,1:0.5,1:0.75,1:0.9,0.5:1,0.75:1,0.9:1"
for b in b17 b20 b21 b22; do echo "$b parts/${b}_k1024.txt k1024"; done | xargs -P 4 -L 1 bash -c '
  python3 -I partial_exp.py ../benchmarks/I99T/i99t/$0/$0_C.bench --part file:$1 --select cone --pairs '"$PAIRS"' \
    --workdir w_partial2/$0_$2 > partial_res2/$0_$2.jsonl 2> partial_res2/$0_$2.err'
touch partial_res2/done.flag
