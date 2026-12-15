#!/usr/bin/env bash
# Faster continuation of gran_prep_fs.sh stages 2-3 on fs (one job, < 12 GB): the ariane133 stuck-at reference with
# all 29 groups in parallel, then the 50 stuck-at die points, P at a time with J ATPG jobs each. Skips finished work.
set -u; cd "$(dirname "$0")"
P=${P:-8}; J=${J:-4}
st() { echo "$(date '+%F %T') $*" >> gran_res/status; }
n=ariane133_tcad25; o=o3d_data/$n
if [ ! -e w_gran/ref_$n.done ]; then
  python3 -I scale.py $o.bench --part file:${o}_flat.die --die 0 --workdir w_gran/ref_$n --faults 100000 \
    --conflict-limit 100000 --jobs 29 --groups $(( $(grep -c ' = ' $o.bench) / 19000 )) > gran_res/ref_$n.jsonl 2> gran_res/ref_$n.err \
    && { touch w_gran/ref_$n.done; st "ref $n ok"; } || st "ref $n FAILED"
fi
point() {
  IFS='|' read -r n lab d <<< "$1"; k=${n}_${lab}_d$d; b=gran_splits/${n}_$lab
  [ -e w_gran/$k.done ] && return 0
  g=$(( $(grep -c ' = ' o3d_data/$n.bench) / 19000 )); [ $g -lt 16 ] && g=16
  python3 -I gran_filter.py $b.bench $b.die $d w_gran/ref_$n/sample.json w_gran/$k.sample.json > /dev/null 2>> gran_res/err \
  && python3 -I scale.py $b.bench --part file:$b.die --die $d --workdir w_gran/$k --q 16 --faults 100000 \
       --conflict-limit 100000 --jobs $J --groups $g --obs-select structural --ff-chain --tap-budget 0.01 \
       --sample-atpg --faults-file w_gran/$k.sample.json > gran_res/sa_$k.jsonl 2> gran_res/$k.err \
  && python3 -I cmp_ceiling.py $b.bench w_gran/$k w_gran/ref_$n > gran_res/rel_$k.json 2>> gran_res/err \
  && { touch w_gran/$k.done; echo "$(date '+%F %T') sa $k ok" >> gran_res/status; } \
  || echo "$(date '+%F %T') sa $k FAILED" >> gran_res/status
}
export -f point; export J
for n in ibex aes jpeg_cadb1021 bp_be_tcad25 ariane133_tcad25; do for lab in k2 k16 k128 k1024 placer; do for d in 0 1; do
  echo "$n|$lab|$d"; done; done; done | xargs -P "$P" -I{} bash -c 'point "$@"' _ {}
touch gran_res/sa.done
