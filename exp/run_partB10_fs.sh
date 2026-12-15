#!/usr/bin/env bash
# Testability-aware partitioning, stage B from the Kumar w = 10 start: exact-objective refinement (part_refine.py) from KaHyPar w = 1 and
# w = 2 starts, k = 256, seeds 1-3, up to 30 rounds. One run at a time. Rows: part_res/stageB10.jsonl.
set -u; cd "$(dirname "$0")"
mkdir -p part_res w_part; rm -f part_res/stageB10.done
export PYTHONPATH=/data/lawhy/dft/pylib
for n in ibex aes jpeg_cadb1021 bp_fe_tcad25 bp_be_tcad25 swerv_cadb1021 swerv_wrapper_tcad25 bp_multi_tcad25 \
         ariane133_tcad25 ariane136_tcad25 bp_tcad25; do
  for w in 10; do for s in 1 2 3; do
    python3 part_refine.py "$PWD" o3d_data/$n w_part cut_kKaHyPar_sea20.ini 256 $w $s 30 \
      >> part_res/stageB10.jsonl 2>> part_res/stageB10.err \
      && echo "$(date '+%F %T') $n w$w s$s ok" >> part_res/stageB10.status || echo "$(date '+%F %T') $n w$w s$s FAILED" >> part_res/stageB10.status
  done; done
done
touch part_res/stageB10.done
