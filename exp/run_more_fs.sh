#!/usr/bin/env bash
# More Open3DBench designs on fs, smallest first, one die at a time (user lawhy is throttled above
# 12 GB). Converts each placed DEF (o3d_def/<placer>/<design>.def) with def2bench.py, then runs
# shared cells (q=16) on both dies. Run from exp/ through fsnative.sh. Status: scale_res/more.status;
# scale_res/more.done when the list ends (check the status file for failures). Quaigh gives up on a
# fault after CLIMIT SAT conflicts (default 100000); one ariane133 group ran for over 8 hours without it.
set -u
cd "$(dirname "$0")"
R=scale_res; mkdir -p $R; P=${PREFIX:-more}  # run names; a new PREFIX keeps results apart from earlier runs
rm -f $R/$P.done
st() { echo "$(date '+%F %T') $*" >> $R/${PREFIX:-more}.status; }
for x in cadb1021/jpeg tcad25/bp_fe tcad25/bp_be cadb1021/swerv tcad25/swerv_wrapper tcad25/bp_multi tcad25/ariane133 \
         tcad25/ariane136 tcad25/bp cadb0013/bp_quad; do
  # cadb1038/bp_quad is left out: that placement puts all logic on one die and only memories on
  # the other (memory-on-logic), which is not the gate-level split studied here.
  p=${x%%/*}; d=${x##*/}; n=${d}_$p; o=o3d_data/$n
  if [ ! -s $o.iodie ]; then
    /usr/bin/time -f "%M KB %e s" -o $R/conv_$n.time python3 -I def2bench.py o3d_def/$x.def o3d_data/NangateOpenCellLibrary_typical.lib $o \
      > $R/conv_$n.log 2>&1 || { st "$n convert FAILED: $(tail -1 $R/conv_$n.log | cut -c1-150)"; continue; }
    st "$n converted: $(cat $R/conv_$n.time); $(grep -c ' = ' $o.bench) gates"
  fi
  g=$(( $(grep -c ' = ' $o.bench) / 19000 )); [ $g -lt 16 ] && g=16
  for die in 0 1; do
    [ -e $R/${P}_${n}_d$die.done ] && continue  # finished earlier; a stopped die reuses its finished groups
    /usr/bin/time -f "%M KB %e s" -o $R/${P}_${n}_d$die.time ./run_scale.sh ${P}_${n}_d$die $o.bench $o.die $die \
      --q 16 --groups $g --jobs ${NJOBS:-12} --faults 100000 --conflict-limit ${CLIMIT:-100000} \
      && st "$n die $die ok: $(cat $R/${P}_${n}_d$die.time)" || st "$n die $die FAILED: $(tail -1 $R/${P}_${n}_d$die.err | cut -c1-150)"
  done
done
touch $R/$P.done
