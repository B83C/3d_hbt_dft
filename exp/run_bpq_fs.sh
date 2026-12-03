#!/usr/bin/env bash
# bp_quad with the current Quaigh on fs: real placement and re-split, both dies. Each die runs the
# shared-cell case (q=16), then the full wrapper on the same fault sample. Run from exp/ through
# fsnative.sh, which waits for any run of the same TAG still going. env: TAG (names the results), NGROUPS, NJOBS per die. Finished groups are reused.
set -u
cd "$(dirname "$0")"
TAG=${TAG:?set TAG}; R=scale_res; mkdir -p $R; rm -f $R/$TAG.done $R/$TAG.failed
die() { n=$1; part=$2; d=$3; a="--groups ${NGROUPS:-192} --jobs ${NJOBS:-10} --faults 100000 --conflict-limit 100000"
  ./run_scale.sh ${TAG}_sh_$n o3d_data/bp_quad.bench $part $d --q 16 $a &&
  ./run_scale.sh ${TAG}_fw_$n o3d_data/bp_quad.bench $part $d --full-wrapper --faults-file w_scale/${TAG}_sh_$n/sample.json $a ||
  echo "$n failed" >> $R/$TAG.failed; }
# One die at a time, NJOBS=6: user lawhy is throttled above 12 GB (cgroup memory.high; memory.max 16 GB), whatever the
# server has free. Four dies at once went over it and spent hours stalled on memory.
while pgrep -u "$(id -u)" -f "[r]un_scale.sh ${TAG}_" >/dev/null; do sleep 60; done
die real_d1 o3d_data/bp_quad.die 1
die real_d0 o3d_data/bp_quad.die 0
die rs10_d0 o3d_data/bp_quad_rs10.die 0
die rs10_d1 o3d_data/bp_quad_rs10.die 1
[ -e $R/$TAG.failed ] || touch $R/$TAG.done
