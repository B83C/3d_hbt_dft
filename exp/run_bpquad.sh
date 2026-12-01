#!/usr/bin/env bash
# bp_quad (1.2 M cells) end to end on wn. Run inside the Nix shell from exp/.
set -u
cd "$(dirname "$0")"
export PATH=~/research/dft/tools/quaigh/target/release:$PATH
X=~/dl/open3dbench/x
log=scale_res/bp_quad_chain.log
mkdir -p scale_res
step() { echo "[$(date +%H:%M:%S)] $*" >> $log; }
step "reconvert with coordinates"
python3 -I def2bench.py $X/binaries/converted_output/default/tcad25/bp_quad.def \
  $X/benchmarks/nangate45/lib/NangateOpenCellLibrary_typical.lib o3d_data/bp_quad >> $log 2>&1
for d in 0 1; do
  step "real placement die $d"
  /run/current-system/sw/bin/time -v ./run_scale.sh bpq_real_d$d o3d_data/bp_quad.bench o3d_data/bp_quad.die $d \
    --q 16 --groups 48 --jobs 4 --faults 100000 >> $log 2>&1
done
step "resplit to 0.1 cross-die nets per cell"
python3 -I resplit.py o3d_data/bp_quad o3d_data/bp_quad_rs10 --target 0.1 >> $log 2>&1
for d in 0 1; do
  step "resplit die $d"
  /run/current-system/sw/bin/time -v ./run_scale.sh bpq_rs10_d$d o3d_data/bp_quad.bench o3d_data/bp_quad_rs10.die $d \
    --q 16 --groups 48 --jobs 4 --faults 100000 >> $log 2>&1
done
step done
touch scale_res/bp_quad_chain.done
