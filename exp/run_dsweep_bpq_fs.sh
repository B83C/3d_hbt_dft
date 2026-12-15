#!/usr/bin/env bash
# bp_quad locality sweep, stuck-at only, on fs (wn1, which held the first run, went down 2026-12-15): rules 1 + 2,
# per-die budget, sharing within d um, graded against the ceiling runs. 3 tasks at a time x 8 ATPG jobs (< 12 GB).
set -u; cd "$(dirname "$0")"
mkdir -p dsweep w_ds; rm -f dsweep/bpq.done
one() {
  IFS='|' read -r d x <<< "$1"; n=bp_quad_cadb0013; o=o3d_data/$n; k=sa_${n}_d${d}_sd${x}
  [ -e dsweep/$k.done ] && return 0
  F=$(awk -v n=$n -v d=$d '$1==n && $2==d {print $3}' tf_budget.txt); sd=""; [ "$x" != inf ] && sd="--share-dist $x"
  g=$(( $(grep -c ' = ' $o.bench) / 19000 ))
  python3 -I scale.py $o.bench --part file:$o.die --die $d --workdir w_ds/$k --q 16 --faults 100000 \
    --conflict-limit 100000 --jobs 8 --groups $g --obs-select structural --ff-chain --tap-budget $F \
    --sample-atpg --faults-file w_scale/obsstr_${n}_d$d/sample.json $sd > dsweep/$k.jsonl 2> dsweep/$k.err \
  && python3 -I cmp_ceiling.py $o.bench w_ds/$k w_scale/ceil_${n}_d$d > dsweep/$k.rel 2>> dsweep/$k.err \
  && { touch dsweep/$k.done; echo "$(date '+%F %T') $k ok" >> dsweep/status; } \
  || echo "$(date '+%F %T') $k FAILED: $(tail -n 1 dsweep/$k.err | cut -c1-150)" >> dsweep/status
}
export -f one
for d in 0 1; do for x in 1 2 5 10 20 50 100 200 500 inf; do echo "$d|$x"; done; done | xargs -P 3 -I{} bash -c 'one "$@"' _ {}
touch dsweep/bpq.done
