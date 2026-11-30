#!/usr/bin/env bash
# Split-ATPG coverage for one large design. Run from exp/.
# usage: run_split.sh <bench> [groups] [parallel jobs] [ctl:obs pairs] [tag]
set -u
cd "$(dirname "$0")"
export PATH=~/.cargo/bin:$PATH
b=$1; G=${2:-8}; J=${3:-4}; PAIRS=${4:-1:1,1:0.75}; TAG=${5:-split}
mkdir -p big_res
python3 -I split_exp.py ../benchmarks/I99T/i99t/$b/${b}_C.bench --part file:parts/${b}_k4096.txt \
  --pairs $PAIRS --groups $G --jobs $J --workdir w_$TAG/$b > big_res/${b}_$TAG.jsonl 2> big_res/${b}_$TAG.err
touch big_res/${b}_$TAG.done
