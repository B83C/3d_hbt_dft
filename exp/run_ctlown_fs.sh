#!/usr/bin/env bash
# Control matrix option B: one control bit per inbound net, no sharing (--ctl-own), stuck-at, rules 1 + 2 at each
# die's per-die budget, same obsstr samples, graded against the ceiling runs. P at a time x J jobs (< 12 GB).
# Rows scale_res/own_*.jsonl, ceil_res/own_vs_ceiling.jsonl, status scale_res/own.status.
set -u; cd "$(dirname "$0")"
P=${P:-6}; J=${J:-4}
one() {
  IFS='|' read -r n d F <<< "$1"; k=own_${n}_d$d; o=o3d_data/$n
  [ -e scale_res/$k.done ] && return 0
  g=$(( $(grep -c ' = ' $o.bench) / 19000 )); [ $g -lt 16 ] && g=16
  python3 -I scale.py $o.bench --part file:$o.die --die $d --workdir w_scale/$k --q 16 --faults 100000 \
    --conflict-limit 100000 --jobs $J --groups $g --obs-select structural --ff-chain --tap-budget $F --ctl-own \
    --sample-atpg --faults-file w_scale/obsstr_${n}_d$d/sample.json > scale_res/$k.jsonl 2> scale_res/$k.err \
  && python3 -I cmp_ceiling.py $o.bench w_scale/$k w_scale/ceil_${n}_d$d > scale_res/$k.rel 2>> scale_res/$k.err \
  && { touch scale_res/$k.done; echo "$(date '+%F %T') $k ok" >> scale_res/own.status; } \
  || echo "$(date '+%F %T') $k FAILED: $(tail -n 1 scale_res/$k.err | cut -c1-120)" >> scale_res/own.status
}
export -f one; export J
awk '{print $1"|"$2"|"$3}' tf_budget.txt | xargs -P "$P" -I{} bash -c 'one "$@"' _ {}
cat scale_res/own_*.rel > ceil_res/own_vs_ceiling.jsonl; touch scale_res/own.done
