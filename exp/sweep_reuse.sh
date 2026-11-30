#!/usr/bin/env bash
# Density sweep of reuse baselines on g7. Run from ~/research/dft/exp.
set -u
export PATH=~/.cargo/bin:$PATH
B=../benchmarks/I99T/i99t
PY=~/research/dft/.venv/bin/python
mkdir -p parts res
jobs=()
for b in b17 b20 b21 b22; do
  for k in 2 16 128 1024; do
    [ -f parts/${b}_k$k.txt ] || $PY -I kpart.py $B/$b/${b}_C.bench parts/${b}_k$k.txt --k $k --config cut_kKaHyPar_sea20.ini 2>/dev/null
    jobs+=("$b file:parts/${b}_k$k.txt k$k")
  done
  for s in 4096 256; do jobs+=("$b cluster:$s S$s"); done
done
printf '%s\n' "${jobs[@]}" | xargs -P 6 -L 1 bash -c '
  b=$0; part=$1; tag=$2
  python3 -I reuse_exp.py ../benchmarks/I99T/i99t/$b/${b}_C.bench --part $part \
    --methods full,lx,wcm2,wcm4,wcm8 --workdir w/${b}_$tag > res/${b}_$tag.jsonl 2> res/${b}_$tag.err'
echo ALLDONE > res/done.flag
