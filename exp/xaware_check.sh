#!/usr/bin/env bash
# Compare X-unaware and X-aware pattern generation when some cross-die inputs float.
# Uses the quaigh fork. Run from exp/ on g7.
set -u
cd "$(dirname "$0")"
export PATH=~/research/dft/tools/quaigh/target/release:$PATH
mkdir -p xaware_res
for b in b20 b22; do
  for mode in "" "--x-aware"; do
    tag=${mode:+xaware}; tag=${tag:-plain}
    python3 -I partial_exp.py ../benchmarks/I99T/i99t/$b/${b}_C.bench --part file:parts/${b}_k1024.txt \
      --select cone --pairs 0.5:1,0.75:1,0.9:1 $mode --workdir w_xaware/${b}_$tag \
      > xaware_res/${b}_$tag.jsonl 2> xaware_res/${b}_$tag.err &
  done
done
wait
touch xaware_res/done.flag
