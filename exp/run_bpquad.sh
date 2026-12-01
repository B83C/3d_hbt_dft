#!/usr/bin/env bash
# bp_quad (1.2 M cells), real placement, both dies, on wn (run_resplit.sh does the re-split). Run inside the Nix shell from exp/.
set -u
cd "$(dirname "$0")"
export PATH=~/research/dft/tools/quaigh/target/release:$PATH
X=~/dl/open3dbench/x
log=scale_res/bp_quad_chain.log
mkdir -p scale_res
step() { echo "[$(date +%H:%M:%S)] $*" >> $log; }
step "reconvert skipped: o3d_data/bp_quad.* already converted with coordinates"
for d in 0 1; do
  step "real placement die $d"
  /run/current-system/sw/bin/time -v ./run_scale.sh bpq_real_d$d o3d_data/bp_quad.bench o3d_data/bp_quad.die $d \
    --q 16 --groups ${NGROUPS:-192} --jobs ${NJOBS:-6} --faults 100000 >> $log 2>&1
done
step done
touch scale_res/bp_quad_chain.done
