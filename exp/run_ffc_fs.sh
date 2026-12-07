#!/usr/bin/env bash
# Structural tap selection plus --ff-chain (no tap on outbound nets driven directly by a scan flip-flop Q),
# targeted ATPG, on the same fault samples as the obsstr runs. One die at a time.
set -u; cd "$(dirname "$0")"
R=scale_res; rm -f $R/ffc.done
st() { echo "$(date '+%F %T') $*" >> $R/ffc.status; }
COMMON="--q 16 --faults 100000 --conflict-limit 100000 --jobs 12 --obs-select structural --ff-chain --sample-atpg"
run() { local tag=$1; shift; [ -e $R/$tag.done ] && return 0
  /usr/bin/time -f "%M KB %e s" -o $R/$tag.time ./run_scale.sh $tag "$@" \
    && st "$tag ok: $(cat $R/$tag.time)" || st "$tag FAILED: $(tail -1 $R/$tag.err | cut -c1-150)"; }
for n in ibex aes jpeg_cadb1021 bp_fe_tcad25 bp_be_tcad25 swerv_cadb1021 swerv_wrapper_tcad25 bp_multi_tcad25 \
         ariane133_tcad25 ariane136_tcad25 bp_tcad25 bp_quad_cadb0013; do
  o=o3d_data/$n; g=$(( $(grep -c ' = ' $o.bench) / 19000 )); [ $g -lt 16 ] && g=16
  for d in 0 1; do
    run ffc_${n}_d$d $o.bench $o.die $d $COMMON --groups $g --faults-file w_scale/obsstr_${n}_d$d/sample.json
  done
done
touch $R/ffc.done
