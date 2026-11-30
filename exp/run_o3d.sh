#!/usr/bin/env bash
# Coverage on Open3DBench logic-on-logic placements (real 3D die split). Run from exp/ on g7.
set -u
cd "$(dirname "$0")"
export PATH=~/research/dft/tools/quaigh/target/release:$PATH
mkdir -p o3d_res
for d in ibex aes; do for die in 0 1; do
  python3 -I partial_exp.py o3d_data/$d.bench --part file:o3d_data/$d.die --die $die --select cone \
    --pairs 1:1,1:0.75,0.9:1 --workdir w_o3d/${d}_$die > o3d_res/${d}_die$die.jsonl 2> o3d_res/${d}_die$die.err &
done; done
wait
touch o3d_res/done.flag
