#!/usr/bin/env bash
# Split-ATPG coverage for one large design. usage: run_split.sh <bench> [groups]. Run from exp/.
set -u
cd "$(dirname "$0")"
export PATH=~/.cargo/bin:$PATH
b=$1; G=${2:-8}
mkdir -p big_res
python3 -I split_exp.py ../benchmarks/I99T/i99t/$b/${b}_C.bench --part file:parts/${b}_k4096.txt \
  --groups $G --workdir w_split/$b > big_res/${b}_split.jsonl 2> big_res/${b}_split.err
touch big_res/${b}_split.done
