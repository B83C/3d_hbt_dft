#!/usr/bin/env bash
# Prior-scheme stuck-at coverage on the granularity splits (closes the assumption in gran_results.md), same
# whole-design samples and references as gran_fs2.sh:
#   muxr  series-MUX reuse: rule 2 + sharing, every outbound net not driven by a flip-flop observed (--ff-chain, all)
#   fw    full wrapper (--full-wrapper)
# P tasks at a time x J ATPG jobs (< 12 GB). Rows gran_res/prior_rel_*.json. Status gran_res/prior_status.
set -u; cd "$(dirname "$0")"
P=${P:-8}; J=${J:-4}
one() {
  IFS='|' read -r n lab d sch <<< "$1"; k=${n}_${lab}_d${d}_$sch; b=gran_splits/${n}_$lab
  [ -e w_gran/$k.done ] && return 0
  g=$(( $(grep -c ' = ' o3d_data/$n.bench) / 19000 )); [ $g -lt 16 ] && g=16
  if [ $sch = fw ]; then a="--full-wrapper"; else a="--ff-chain"; fi
  python3 -I scale.py $b.bench --part file:$b.die --die $d --workdir w_gran/$k --q 16 --faults 100000 \
     --conflict-limit 100000 --jobs $J --groups $g $a --sample-atpg --faults-file w_gran/${n}_${lab}_d$d.sample.json \
     > gran_res/prior_$k.jsonl 2> gran_res/prior_$k.err \
  && python3 -I cmp_ceiling.py $b.bench w_gran/$k w_gran/ref_$n > gran_res/prior_rel_$k.json 2>> gran_res/err \
  && { touch w_gran/$k.done; echo "$(date '+%F %T') $k ok" >> gran_res/prior_status; } \
  || echo "$(date '+%F %T') $k FAILED: $(tail -n 1 gran_res/prior_$k.err | cut -c1-120)" >> gran_res/prior_status
}
export -f one; export J
for n in ${DESIGNS:-ibex bp_be_tcad25 aes jpeg_cadb1021 ariane133_tcad25}; do for lab in k2 k16 k128 k1024 placer; do
  for d in 0 1; do for sch in muxr fw; do echo "$n|$lab|$d|$sch"; done; done; done; done | xargs -P "$P" -I{} bash -c 'one "$@"' _ {}
touch gran_res/prior.done
