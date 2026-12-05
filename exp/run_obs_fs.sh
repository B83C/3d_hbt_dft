#!/usr/bin/env bash
# Structural observation selection (scale.py --obs-select structural) on fs: grade each die with only
# the outbound taps some fault needs as its last path to an observation point, on the same fault
# sample as the full-observation run, so the two coverages compare fault for fault.
# ibex and aes first (their full-observation run is made here too), then the Open3DBench dies against
# their fix_* runs, smallest first, one die at a time (user lawhy is throttled above 12 GB).
# Run from exp/ through fsnative.sh. Status: scale_res/obs.status; scale_res/obs.done at the end.
set -u
cd "$(dirname "$0")"
R=scale_res; mkdir -p $R; rm -f $R/obs.done
st() { echo "$(date '+%F %T') $*" >> $R/obs.status; }
COMMON="--q 16 --faults 100000 --conflict-limit ${CLIMIT:-100000} --jobs ${NJOBS:-12}"
run() {  # run <tag> <bench> <die file> <die> [extra]
  local tag=$1; shift
  [ -e $R/$tag.done ] && return 0
  /usr/bin/time -f "%M KB %e s" -o $R/$tag.time ./run_scale.sh $tag "$@" \
    && st "$tag ok: $(cat $R/$tag.time)" || st "$tag FAILED: $(tail -1 $R/$tag.err | cut -c1-150)"
}
for d in ibex aes; do for die in 0 1; do
  run obsall_${d}_d$die o3d_data/$d.bench o3d_data/$d.die $die $COMMON --groups 16
  run obsstr_${d}_d$die o3d_data/$d.bench o3d_data/$d.die $die $COMMON --groups 16 --obs-select structural \
    --faults-file w_scale/obsall_${d}_d$die/sample.json
done; done
for n in jpeg_cadb1021 bp_fe_tcad25 bp_be_tcad25 swerv_cadb1021 swerv_wrapper_tcad25 bp_multi_tcad25 \
         ariane133_tcad25 ariane136_tcad25 bp_tcad25 bp_quad_cadb0013; do
  o=o3d_data/$n
  g=$(( $(grep -c ' = ' $o.bench) / 19000 )); [ $g -lt 16 ] && g=16  # as in run_more_fs.sh
  for die in 0 1; do
    [ -s w_scale/fix_${n}_d$die/sample.json ] || { st "obsstr_${n}_d$die skipped: no fix run"; continue; }
    run obsstr_${n}_d$die $o.bench $o.die $die $COMMON --groups $g --obs-select structural \
      --faults-file w_scale/fix_${n}_d$die/sample.json
  done
done
touch $R/obs.done
