#!/usr/bin/env bash
# Tap budget sweep: structural selection + flip-flop rule, then drop the taps protecting the least logic up
# to a budget of observed nodes (--tap-budget). Targeted ATPG on the obsstr samples. One die at a time.
set -u; cd "$(dirname "$0")"
R=scale_res; rm -f $R/tb.done
st() { echo "$(date '+%F %T') $*" >> $R/tb.status; }
COMMON="--q 16 --faults 100000 --conflict-limit 100000 --jobs 12 --obs-select structural --ff-chain --sample-atpg"
run() { local tag=$1; shift; [ -e $R/$tag.done ] && return 0
  /usr/bin/time -f "%M KB %e s" -o $R/$tag.time ./run_scale.sh $tag "$@" \
    && st "$tag ok: $(cat $R/$tag.time)" || st "$tag FAILED: $(tail -n 1 $R/$tag.err | cut -c1-150)"; }
for b in 01 005 02; do
  for n in ibex aes jpeg_cadb1021 bp_fe_tcad25 bp_be_tcad25 swerv_cadb1021 swerv_wrapper_tcad25 bp_multi_tcad25 \
           ariane133_tcad25 ariane136_tcad25 bp_tcad25 bp_quad_cadb0013; do
    o=o3d_data/$n; g=$(( $(grep -c ' = ' $o.bench) / 19000 )); [ $g -lt 16 ] && g=16
    for d in 0 1; do
      run tb${b}_${n}_d$d $o.bench $o.die $d $COMMON --groups $g --tap-budget 0.$b \
        --faults-file w_scale/obsstr_${n}_d$d/sample.json
    done
  done
done
touch $R/tb.done
