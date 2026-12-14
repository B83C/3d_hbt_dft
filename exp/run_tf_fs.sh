#!/usr/bin/env bash
# At-speed (launch-on-capture transition) coverage on all 24 dies, 1000 sampled sites per die, each die at its
# per-die tap budget (tf_budget.txt from adaptive_budget.py). Modes per die: undivided design; pre-bond as is;
# + injectors on flip-flop D inputs from the other die; + inbound nets share only flip-flops; + every injector
# source launches (upper bound). Smallest designs first. Run from exp/ through fsnative.sh.
# Rows: tf_res/o3d_tf.jsonl. Status: tf_res/o3d_tf.status.
set -u; cd "$(dirname "$0")"
mkdir -p tf_res w_tf; rm -f tf_res/o3d_tf.done
st() { echo "$(date '+%F %T') $*" >> tf_res/o3d_tf.status; }
for n in aes ibex bp_fe_tcad25 bp_be_tcad25 jpeg_cadb1021 swerv_cadb1021 swerv_wrapper_tcad25 bp_multi_tcad25 \
         ariane133_tcad25 ariane136_tcad25 bp_tcad25 bp_quad_cadb0013; do
  [ -s o3d_data/$n.ff ] || { st "$n SKIPPED: no .ff"; continue; }
  for d in 0 1; do
    F=$(awk -v n=$n -v d=$d '$1==n && $2==d {print $3}' tf_budget.txt)
    for m in "--full" "--tap-budget $F" "--tap-budget $F --ffd-inject" "--tap-budget $F --ffd-inject --share-ff-only" \
             "--tap-budget $F --ffd-inject --share-ff-only --launch"; do
      k="${n}_d${d}_$(echo $m | tr -d ' -')"; [ -e tf_res/$k.done ] && continue
      /usr/bin/time -f "%M KB %e s" -o tf_res/$k.time python3 -I tf_loc.py o3d_data/$n --die $d $m --sites 1000 \
          --workdir w_tf >> tf_res/o3d_tf.jsonl 2>> tf_res/o3d_tf.err \
        && { touch tf_res/$k.done; st "$k ok: $(cat tf_res/$k.time)"; } || st "$k FAILED: $(tail -n 1 tf_res/o3d_tf.err | cut -c1-150)"
    done
  done
done
touch tf_res/o3d_tf.done
