#!/usr/bin/env bash
# KaHyPar partitions for large ITC99 designs at about 0.1 cross-die nets per gate. Run on g7 from exp/.
set -u
cd "$(dirname "$0")"
PY=~/research/dft/.venv/bin/python
for spec in "b19 4096"; do
  set -- $spec
  [ -f parts/$1_k$2.txt ] || $PY -I kpart.py ../benchmarks/I99T/i99t/$1/$1_C.bench parts/$1_k$2.txt --k $2 --config cut_kKaHyPar_sea20.ini 2>/dev/null
done
