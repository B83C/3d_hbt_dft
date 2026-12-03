#!/usr/bin/env bash
# Design ceiling for each pre-bond die: the same sampled faults graded on the undivided full-scan
# design (no split, no DFT). A fault missed on the die but detected here is lost because of the
# split; one missed in both is untestable in the full chip. Run from exp/ through fsnative.sh,
# after run_more_fs.sh. Compare with cmp_wrapper.py. Status: scale_res/ceil.status.
set -u
cd "$(dirname "$0")"
R=scale_res; st() { echo "$(date '+%F %T') $*" >> $R/ceil.status; }; rm -f $R/ceil.done
for n in jpeg_cadb1021 bp_multi_tcad25 ariane133_tcad25 ariane136_tcad25 bp_tcad25 bp_quad_cadb0013; do
  o=o3d_data/$n
  [ -s ${o}_flat.die ] || { sed 's/.*/0/' $o.die > ${o}_flat.die; awk '{print $1, $2, 0}' $o.iodie > ${o}_flat.iodie; }
  g=$(( $(grep -c ' = ' $o.bench) / 19000 )); [ $g -lt 16 ] && g=16
  for d in 0 1; do
    smp=w_scale/more_${n}_d$d/sample.json; [ -s $smp ] || continue
    [ $(grep -o '"die_gates": [0-9]*' $R/more_${n}_d$d.jsonl | grep -o '[0-9]*$') -gt 100 ] || continue
    [ -e $R/ceil_${n}_d$d.done ] && continue
    ./run_scale.sh ceil_${n}_d$d $o.bench ${o}_flat.die 0 --faults-file $smp --groups $g --jobs ${NJOBS:-12} \
      --faults 100000 --conflict-limit 100000 && st "$n die $d ok" || st "$n die $d FAILED: $(tail -1 $R/ceil_${n}_d$d.err | cut -c1-150)"
  done
done
touch $R/ceil.done
