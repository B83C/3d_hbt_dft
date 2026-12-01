#!/usr/bin/env bash
# Overnight improvement batch. usage: overnight.sh <share|obsgreedy> [parallel]. Run from exp/.
# Env: OUT (default night_res), so reruns with another Quaigh stay separate. A die that fails or times
# out keeps its partial rows; $mode.failed lists it. Needs the quaigh fork at ~/research/dft/tools/quaigh/target/release.
set -u
cd "$(dirname "$0")"
export PATH=~/research/dft/tools/quaigh/target/release:$PATH
mode=$1; par=${2:-8}
export OUT=${OUT:-night_res}
mkdir -p "$OUT"
rm -f "$OUT/$mode.done" "$OUT/$mode.failed"
B=../benchmarks/I99T/i99t
{
  for b in b17 b20 b21 b22; do echo "$b $B/$b/${b}_C.bench file:parts/${b}_k1024.txt 0"; done
  for d in ibex aes; do for die in 0 1; do echo "${d}_d$die o3d_data/$d.bench file:o3d_data/$d.die $die"; done; done
} | xargs -P $par -L 1 bash -c '
  timeout 14400 python3 -I improve_exp.py $1 --part $2 --die $3 --mode '"$mode"' --qs 4,8,16,32 --step 0.05 \
    --workdir w_imp_$OUT/'"$mode"'_$0 > $OUT/'"$mode"'_$0.jsonl 2> $OUT/'"$mode"'_$0.err \
    || echo "$0 exit $?" >> $OUT/'"$mode"'.failed'
touch "$OUT/$mode.done"
