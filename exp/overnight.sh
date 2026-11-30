#!/usr/bin/env bash
# Overnight improvement batch. usage: overnight.sh <share|obsgreedy> [parallel]. Run from exp/.
# Needs the quaigh fork at ~/research/dft/tools/quaigh/target/release.
set -u
cd "$(dirname "$0")"
export PATH=~/research/dft/tools/quaigh/target/release:$PATH
mode=$1; par=${2:-8}
mkdir -p night_res
B=../benchmarks/I99T/i99t
{
  for b in b17 b20 b21 b22; do echo "$b $B/$b/${b}_C.bench file:parts/${b}_k1024.txt 0"; done
  for d in ibex aes; do for die in 0 1; do echo "${d}_d$die o3d_data/$d.bench file:o3d_data/$d.die $die"; done; done
} | xargs -P $par -L 1 bash -c '
  timeout 14400 python3 -I improve_exp.py $1 --part $2 --die $3 --mode '"$mode"' --qs 4,8,16,32 --step 0.05 \
    --workdir w_imp/'"$mode"'_$0 > night_res/'"$mode"'_$0.jsonl 2> night_res/'"$mode"'_$0.err'
touch night_res/$mode.done
