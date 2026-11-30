#!/usr/bin/env bash
# Diagnose aes die-0 coverage: intrinsic ceiling (undivided design) and sharing (q=1). Run from exp/ on g7.
set -u
cd "$(dirname "$0")"
export PATH=~/research/dft/tools/quaigh/target/release:$PATH
mkdir -p o3d_res
python3 -I validate_fsim.py o3d_data/aes.bench > o3d_res/aes_undivided.txt 2>&1 &
python3 -I partial_exp.py o3d_data/aes.bench --part file:o3d_data/aes.die --die 0 --select cone --pairs 1:1 --q 1 \
  --workdir w_o3d/aes_0_q1 > o3d_res/aes_die0_q1.jsonl 2> o3d_res/aes_die0_q1.err &
wait
touch o3d_res/diag.done
