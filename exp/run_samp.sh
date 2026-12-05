#!/usr/bin/env bash
# Targeted ATPG (--sample-atpg) against the full-ATPG run of the same die and sample.
cd "$(dirname "$0")"
n=bp_quad_cadb0013; o=o3d_data/$n; g=$(( $(grep -c ' = ' $o.bench) / 19000 ))
/usr/bin/time -f "%M KB %e s" -o scale_res/sampx_${n}_d1.time ./run_scale.sh sampx_${n}_d1 $o.bench $o.die 1 \
  --q 16 --faults 100000 --conflict-limit 100000 --jobs 12 --groups $g --sample-atpg \
  --faults-file w_scale/fix_${n}_d1/sample.json
touch scale_res/sampx.done
