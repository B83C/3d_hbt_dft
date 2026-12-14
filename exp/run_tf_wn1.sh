#!/usr/bin/env bash
# At-speed runs of run_tf_fs.sh, on wn1 with P dies in parallel (each task: one die, one mode).
# usage: run_tf_wn1.sh [P]   from ~/tf/exp. Rows: tf_res/o3d_tf.jsonl (one file per task, merged at the end).
set -u; cd "$(dirname "$0")"
export PATH=$HOME/research/quaigh/target/release:$PATH
P=${1:-6}; mkdir -p tf_res w_tf; rm -f tf_res/o3d_tf.done
tasks() {
  for n in aes ibex bp_fe_tcad25 bp_be_tcad25 jpeg_cadb1021 swerv_cadb1021 swerv_wrapper_tcad25 bp_multi_tcad25 \
           ariane133_tcad25 ariane136_tcad25 bp_tcad25 bp_quad_cadb0013; do
    [ -s o3d_data/$n.ff ] || continue
    for d in 0 1; do
      F=$(awk -v n=$n -v d=$d '$1==n && $2==d {print $3}' tf_budget.txt)
      for m in "--full" "--tap-budget $F" "--tap-budget $F --ffd-inject" "--tap-budget $F --ffd-inject --share-ff-only" \
               "--tap-budget $F --ffd-inject --share-ff-only --launch"; do
        echo "$n|$d|$m"
      done
    done
  done
}
one() {
  IFS='|' read -r n d m <<< "$1"
  k="${n}_d${d}_$(echo $m | tr -d ' -')"; [ -e tf_res/$k.done ] && return 0
  if python3 -I tf_loc.py o3d_data/$n --die $d $m --sites 1000 --workdir w_tf/$k > tf_res/$k.jsonl 2> tf_res/$k.err; then
    touch tf_res/$k.done; echo "$(date '+%F %T') $k ok" >> tf_res/o3d_tf.status
  else echo "$(date '+%F %T') $k FAILED: $(tail -n 1 tf_res/$k.err | cut -c1-150)" >> tf_res/o3d_tf.status; fi
}
export -f one
tasks | xargs -P "$P" -I{} bash -c 'one "$@"' _ {}
cat tf_res/*.jsonl > tf_res/o3d_tf.jsonl
touch tf_res/o3d_tf.done
