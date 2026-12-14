#!/usr/bin/env bash
# Testability-aware partitioning, stage A2 (weights 2, 3): KaHyPar with flip-flop-output nets cheap to cut, taps by rules 1, 1+2.
# One design at a time. Run from exp/ through fsnative.sh. Rows: part_res/stageA2.jsonl. Status: part_res/stageA2.status.
set -u; cd "$(dirname "$0")"
mkdir -p part_res w_part; rm -f part_res/stageA2.done
export PYTHONPATH=/data/lawhy/dft/pylib
for n in ibex aes jpeg_cadb1021 bp_fe_tcad25 bp_be_tcad25 swerv_cadb1021 swerv_wrapper_tcad25 bp_multi_tcad25 \
         ariane133_tcad25 ariane136_tcad25 bp_tcad25; do
  python3 part_kp.py "$PWD" o3d_data/$n w_part cut_kKaHyPar_sea20.ini 64,256 2,3 1,2,3,4,5 \
    >> part_res/stageA2.jsonl 2>> part_res/stageA2.err \
    && echo "$(date '+%F %T') $n ok" >> part_res/stageA2.status || echo "$(date '+%F %T') $n FAILED" >> part_res/stageA2.status
done
touch part_res/stageA2.done
