#!/usr/bin/env bash
# Locality-aware sharing sweep: a net shares a cell only with nets within Manhattan distance d (um).
# Per die and d: stuck-at (scale.py, rules 1 + 2 + per-die budget, targeted ATPG on the obsstr sample, graded
# against the ceiling run -> cmp_ceiling rel) and at-speed (tf_loc.py recipe 1-4, relative to w_tf2 full_hi).
# Small dies P at a time, bp_quad alone at the end (memory). usage: run_dsweep_wn1.sh [P]  from ~/tf/exp.
# Rows: dsweep/sa_*.jsonl (scale), dsweep/sa_*.rel (cmp_ceiling), dsweep/tf_*.jsonl; status dsweep/status.
set -u; cd "$(dirname "$0")"
export PATH=$HOME/research/quaigh/target/release:$PATH
P=${1:-4}; mkdir -p dsweep w_ds; rm -f dsweep/done
DS="1 2 5 10 20 50 100 200 500 inf"
tasks() {  # name|die|d|kind
  for n in "$@"; do for d in 0 1; do for x in $DS; do echo "$n|$d|$x|sa"; echo "$n|$d|$x|tf"; done; done; done
}
one() {
  IFS='|' read -r n d x kind <<< "$1"
  k="${kind}_${n}_d${d}_sd${x}"; [ -e dsweep/$k.done ] && return 0
  F=$(awk -v n=$n -v d=$d '$1==n && $2==d {print $3}' tf_budget.txt)
  o=o3d_data/$n; sd=""; [ "$x" != inf ] && sd="--share-dist $x"
  if [ $kind = sa ]; then
    g=$(( $(grep -c ' = ' $o.bench) / 19000 )); [ $g -lt 16 ] && g=16
    python3 -I scale.py $o.bench --part file:$o.die --die $d --workdir w_ds/$k --q 16 --faults 100000 \
      --conflict-limit 100000 --jobs ${JOBS:-4} --groups $g --obs-select structural --ff-chain --tap-budget $F \
      --sample-atpg --faults-file w_scale/obsstr_${n}_d$d/sample.json $sd > dsweep/$k.jsonl 2> dsweep/$k.err \
    && python3 -I cmp_ceiling.py $o.bench w_ds/$k w_scale/ceil_${n}_d$d > dsweep/$k.rel 2>> dsweep/$k.err
  else
    python3 -I tf_loc.py $o --die $d --tap-budget $F --no-ff-chain --ffd-inject --share-ff-only --launch $sd \
      --sites 1000 --workdir w_ds/$k > dsweep/$k.jsonl 2> dsweep/$k.err
  fi
  if [ $? -eq 0 ]; then touch dsweep/$k.done; echo "$(date '+%F %T') $k ok" >> dsweep/status
  else echo "$(date '+%F %T') $k FAILED: $(tail -n 1 dsweep/$k.err | cut -c1-150)" >> dsweep/status; fi
}
export -f one
tasks ibex aes jpeg_cadb1021 ariane133_tcad25 | xargs -P "$P" -I{} bash -c 'one "$@"' _ {}
JOBS=12 tasks bp_quad_cadb0013 | JOBS=12 xargs -P 1 -I{} bash -c 'one "$@"' _ {}
touch dsweep/done
