#!/usr/bin/env bash
# At-speed, corrected: per die, the undivided reference at conflict limit 100,000 (aborts recorded) and the
# at-speed recipe (rule 2 off, flip-flop D injectors, flip-flop-only sharing), without and with launch-capable
# dedicated cells, at the die's per-die budget. 1000 sites, same sample as run_tf_wn1.sh. P tasks in parallel.
# usage: run_tf2_wn1.sh [P]   from ~/tf/exp, after run_tf_wn1.sh. Rows: tf2_res/*.jsonl; sites: w_tf2/<task>/.
set -u; cd "$(dirname "$0")"
export PATH=$HOME/research/quaigh/target/release:$PATH
until [ -e tf_res/o3d_tf.done ]; do sleep 60; done
P=${1:-6}; mkdir -p tf2_res w_tf2; rm -f tf2_res/done
tasks() {
  for n in aes ibex bp_fe_tcad25 bp_be_tcad25 jpeg_cadb1021 swerv_cadb1021 swerv_wrapper_tcad25 bp_multi_tcad25 \
           ariane133_tcad25 ariane136_tcad25 bp_tcad25 bp_quad_cadb0013; do
    for d in 0 1; do
      F=$(awk -v n=$n -v d=$d '$1==n && $2==d {print $3}' tf_budget.txt)
      echo "$n|$d|full_hi|--full --limit 100000"
      echo "$n|$d|recipe|--tap-budget $F --no-ff-chain --ffd-inject --share-ff-only"
      echo "$n|$d|recipe_launch|--tap-budget $F --no-ff-chain --ffd-inject --share-ff-only --launch"
    done
  done
}
one() {
  IFS='|' read -r n d name m <<< "$1"
  k="${n}_d${d}_$name"; [ -e tf2_res/$k.done ] && return 0
  if python3 -I tf_loc.py o3d_data/$n --die $d $m --sites 1000 --workdir w_tf2/$k > tf2_res/$k.jsonl 2> tf2_res/$k.err; then
    touch tf2_res/$k.done; echo "$(date '+%F %T') $k ok" >> tf2_res/status
  else echo "$(date '+%F %T') $k FAILED: $(tail -n 1 tf2_res/$k.err | cut -c1-150)" >> tf2_res/status; fi
}
export -f one
tasks | xargs -P "$P" -I{} bash -c 'one "$@"' _ {}
touch tf2_res/done
