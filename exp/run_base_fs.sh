#!/usr/bin/env bash
# Baselines for the tap budget, one die at a time, same fault samples as the tb runs:
#  nr<b>: drop as many kept taps as tb<b> did, but ranked by NodeRank error flow (--tap-rank noderank)
#  fw:    full wrapper, a dedicated control and observation cell on every cross-die signal
# then test coverage of each against the undivided design (ceil runs) -> ceil_res/base_vs_ceiling.jsonl.
# Run from exp/ through fsnative.sh. Status: scale_res/base.status.
set -u; cd "$(dirname "$0")"
R=scale_res; rm -f $R/base.done
st() { echo "$(date '+%F %T') $*" >> $R/base.status; }
COMMON="--q 16 --faults 100000 --conflict-limit 100000 --jobs 12 --obs-select structural --ff-chain --sample-atpg"
run() { local tag=$1; shift; [ -e $R/$tag.done ] && return 0
  /usr/bin/time -f "%M KB %e s" -o $R/$tag.time ./run_scale.sh $tag "$@" \
    && st "$tag ok: $(cat $R/$tag.time)" || st "$tag FAILED: $(tail -n 1 $R/$tag.err | cut -c1-150)"; }
D="ibex aes jpeg_cadb1021 bp_fe_tcad25 bp_be_tcad25 swerv_cadb1021 swerv_wrapper_tcad25 bp_multi_tcad25
   ariane133_tcad25 ariane136_tcad25 bp_tcad25 bp_quad_cadb0013"
for b in 01 005 02; do for n in $D; do
  o=o3d_data/$n; g=$(( $(grep -c ' = ' $o.bench) / 19000 )); [ $g -lt 16 ] && g=16
  for d in 0 1; do
    k=$(tail -n 1 $R/tb${b}_${n}_d$d.jsonl | python3 -c 'import json,sys; print(json.load(sys.stdin)["tap_budget"]["taps_dropped"])')
    run nr${b}_${n}_d$d $o.bench $o.die $d $COMMON --groups $g --tap-drop $k --tap-rank noderank \
      --faults-file w_scale/obsstr_${n}_d$d/sample.json
  done
done; done
for n in $D; do
  o=o3d_data/$n; g=$(( $(grep -c ' = ' $o.bench) / 19000 )); [ $g -lt 16 ] && g=16
  for d in 0 1; do
    run fw_${n}_d$d $o.bench $o.die $d --q 16 --faults 100000 --conflict-limit 100000 --jobs 12 --sample-atpg \
      --full-wrapper --groups $g --faults-file w_scale/obsstr_${n}_d$d/sample.json
  done
done
out=ceil_res/base_vs_ceiling.jsonl; rm -f $out
for n in $D; do for d in 0 1; do for t in nr005 nr01 nr02 fw; do
  python3 -I cmp_ceiling.py o3d_data/$n.bench w_scale/${t}_${n}_d$d w_scale/ceil_${n}_d$d >> $out 2>> ceil_res/base_ceil.err
done; done; done
touch $R/base.done
