#!/usr/bin/env bash
# Partition re-cost: regenerate min-cut (w 1), Kumar (w 10) and ours (w 2 + refine) splits at k = 256, seeds 1-3,
# save them, and cost each with dedicated cells and under Kumar's model (part_recost.py). Waits for the
# granularity job (one fs job at a time). Rows: part_res/recost.jsonl.
set -u; cd "$(dirname "$0")"
until [ -e part_res/gran.done ]; do sleep 60; done
mkdir -p part_res w_part/recost; rm -f part_res/recost.done
export PYTHONPATH=/data/lawhy/dft/pylib
for n in ibex aes jpeg_cadb1021 bp_fe_tcad25 bp_be_tcad25 swerv_cadb1021 swerv_wrapper_tcad25 bp_multi_tcad25 \
         ariane133_tcad25 ariane136_tcad25 bp_tcad25; do
  for s in 1 2 3; do
    for spec in "mincut 1 0" "kumar 10 0" "ours 2 30"; do
      set -- $spec; lab=$1; w=$2; R=$3; p=w_part/recost/${n}_${lab}_s$s
      python3 part_refine.py "$PWD" o3d_data/$n w_part cut_kKaHyPar_sea20.ini 256 $w $s $R $p > /dev/null 2>> part_res/recost.err \
        && python3 part_recost.py "$PWD" o3d_data/$n $p ${lab}_s$s >> part_res/recost.jsonl 2>> part_res/recost.err \
        && echo "$(date '+%F %T') $n $lab s$s ok" >> part_res/recost.status || echo "$(date '+%F %T') $n $lab s$s FAILED" >> part_res/recost.status
    done
  done
done
touch part_res/recost.done
