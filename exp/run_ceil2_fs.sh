#!/usr/bin/env bash
# Design ceiling for the 12 dies run_ceiling_fs.sh left out (aes, ibex, bp_fe, bp_be, swerv, swerv_wrapper):
# the same sampled faults as the ffc/tb runs (obsstr sample) graded on the undivided full-scan design, then
# test coverage of each tap-budget run against it (cmp_ceiling rel), appended to ceil_res/tb_vs_ceiling.jsonl.
# One die at a time. Run from exp/ through fsnative.sh. Status: scale_res/ceil2.status.
set -u
cd "$(dirname "$0")"
R=scale_res; st() { echo "$(date '+%F %T') $*" >> $R/ceil2.status; }; rm -f $R/ceil2.done
for n in ibex aes bp_fe_tcad25 bp_be_tcad25 swerv_cadb1021 swerv_wrapper_tcad25; do
  o=o3d_data/$n
  [ -s ${o}_flat.die ] || { sed 's/.*/0/' $o.die > ${o}_flat.die; awk '{print $1, $2, 0}' $o.iodie > ${o}_flat.iodie; }
  g=$(( $(grep -c ' = ' $o.bench) / 19000 )); [ $g -lt 16 ] && g=16
  for d in 0 1; do
    smp=w_scale/obsstr_${n}_d$d/sample.json
    if [ ! -e $R/ceil_${n}_d$d.done ]; then
      /usr/bin/time -f "%M KB %e s" -o $R/ceil_${n}_d$d.time ./run_scale.sh ceil_${n}_d$d $o.bench ${o}_flat.die 0 \
        --faults-file $smp --groups $g --jobs ${NJOBS:-12} --faults 100000 --conflict-limit 100000 \
        && st "$n die $d ok: $(cat $R/ceil_${n}_d$d.time)" \
        || { st "$n die $d FAILED: $(tail -1 $R/ceil_${n}_d$d.err | cut -c1-150)"; continue; }
    fi
    for t in ffc tb005 tb01 tb02; do
      python3 -I cmp_ceiling.py $o.bench w_scale/${t}_${n}_d$d w_scale/ceil_${n}_d$d \
        >> ceil_res/tb_vs_ceiling.jsonl 2>> ceil_res/tb_ceil2.err
    done
  done
done
touch $R/ceil2.done
