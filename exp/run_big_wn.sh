#!/usr/bin/env bash
# 5 M-gate-class run on wn: four independent copies of bp_quad, each with the 0.1-density re-split,
# so about 4.7 M cells and 560 k cross-die signals. Shared cells (q=16), both dies, one at a time.
# Run from exp/ with python3 and the Quaigh fork available. Writes scale_res/bpx4.done or .failed.
set -u
cd "$(dirname "$0")"
export PATH=~/research/dft/tools/quaigh/target/release:$PATH
R=scale_res; mkdir -p $R; rm -f $R/bpx4.done $R/bpx4.failed
log=$R/bpx4.log; step() { echo "[$(date '+%F %T')] $*" >> $log; }
if [ ! -s o3d_data/bpx4_rs10.iodie ]; then
  step "replicate"; python3 -I replicate.py o3d_data/bp_quad o3d_data/bp_quad_rs10.die o3d_data/bpx4_rs10 4 >> $log 2>&1 || { step "replicate failed"; echo replicate > $R/bpx4.failed; exit 1; }
fi
for d in 0 1; do
  step "die $d start"
  /run/current-system/sw/bin/time -v ./run_scale.sh bpx4_rs10_d$d o3d_data/bpx4_rs10.bench o3d_data/bpx4_rs10.die $d \
    --q 16 --groups 768 --jobs ${NJOBS:-10} --faults 100000 2> $R/bpx4_d$d.time || echo "die $d" >> $R/bpx4.failed
  step "die $d end: $(grep -E 'Maximum resident|Elapsed' $R/bpx4_d$d.time | tr -s ' ' | tr '\n' ';')"
done
[ -e $R/bpx4.failed ] || touch $R/bpx4.done
