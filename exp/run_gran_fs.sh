#!/usr/bin/env bash
# Cut-granularity sweep, structural part (part_gran.py), 5 designs, one at a time. Rows: part_res/gran.jsonl.
set -u; cd "$(dirname "$0")"
mkdir -p part_res w_part; rm -f part_res/gran.done
export PYTHONPATH=/data/lawhy/dft/pylib
while read n a; do
  python3 part_gran.py "$PWD" o3d_data/$n w_part cut_kKaHyPar_sea20.ini $a >> part_res/gran.jsonl 2>> part_res/gran.err \
    && echo "$(date '+%F %T') $n ok" >> part_res/gran.status || echo "$(date '+%F %T') $n FAILED" >> part_res/gran.status
done <<'L'
ibex 22500
aes 15625
jpeg_cadb1021 90000
bp_be_tcad25 300000
ariane133_tcad25 1000000
L
touch part_res/gran.done
