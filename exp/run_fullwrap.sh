#!/usr/bin/env bash
# Full-wrapper baselines on the same fault samples as the shared-cell bp_quad runs (wn1).
set -u
cd "$(dirname "$0")"; rm -f scale_res/fullwrap.done
run() { tag=$1; part=$2; d=$3; smp=$4
  ./run_scale.sh fw_$tag o3d_data/bp_quad.bench $part $d --full-wrapper --faults-file $smp \
    --groups 192 --jobs ${NJOBS:-10} --faults 100000 || exit 1; }
run rs10_d0 o3d_data/bp_quad_rs10.die 0 w_scale/bpq_rs10_d0/sample.json
run rs10_d1 o3d_data/bp_quad_rs10.die 1 w_scale/bpq_rs10_d1/sample.json
run real_d0 o3d_data/bp_quad.die 0 o3d_data/sample_real_d0.json
touch scale_res/fullwrap.done
