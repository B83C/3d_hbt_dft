#!/usr/bin/env bash
# Coverage on large ITC99 designs (b18, b19) at hybrid-bond density, honest grading.
# Runs one design at a time: b19's cone bitsets need most of a 16 GB machine.
# Run inside the Nix shell from exp/.
set -u
cd "$(dirname "$0")"
mkdir -p big_res
for b in b18 b19; do
  /usr/bin/env time -v python3 -I partial_exp.py ../benchmarks/I99T/i99t/$b/${b}_C.bench --part file:parts/${b}_k4096.txt \
      --select cone --pairs 1:1,1:0.75 --workdir w_big/$b > big_res/$b.jsonl 2> big_res/$b.err
done
touch big_res/done.flag
