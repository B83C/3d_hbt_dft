#!/usr/bin/env bash
# Re-split bp_quad to 0.1 cross-die nets per cell and run both dies (wn1). Needs python3 on PATH.
# usage: run_resplit.sh   (env: DIES, NGROUPS, NJOBS). Finished groups are reused on a rerun.
set -u
cd "$(dirname "$0")"
export PATH=~/research/dft/tools/quaigh/target/release:$PATH
mkdir -p scale_res
log=scale_res/bp_quad_resplit.log
step() { echo "[$(date +%H:%M:%S)] $*" >> $log; }
rm -f scale_res/bp_quad_resplit.done
step "resplit to 0.1 cross-die nets per cell"
[ -s o3d_data/bp_quad_rs10.iodie ] || python3 -I resplit.py o3d_data/bp_quad o3d_data/bp_quad_rs10 --target 0.1 >> $log 2>&1 || { step "resplit failed"; exit 1; }
for d in ${DIES:-0 1}; do
  step "resplit die $d"
  ./run_scale.sh bpq_rs10_d$d o3d_data/bp_quad.bench o3d_data/bp_quad_rs10.die $d \
    --q 16 --groups ${NGROUPS:-192} --jobs ${NJOBS:-8} --faults 100000 >> $log 2>&1 || { step "die $d failed"; exit 1; }
done
step done
touch scale_res/bp_quad_resplit.done
