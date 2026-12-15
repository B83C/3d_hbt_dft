#!/usr/bin/env bash
# Granularity sweep, ATPG part on fs (one job): save splits, whole-design at-speed sites, stuck-at undivided
# references (100k-fault whole-design sample) and the stuck-at die points (rules 1 + 2, 1 % budget), graded with
# cmp_ceiling against the reference. Rows: gran_res/sa.jsonl (scale) + gran_res/sa_rel.jsonl. Status gran_res/status.
set -u; cd "$(dirname "$0")"
export PYTHONPATH=/data/lawhy/dft/pylib
mkdir -p gran_res gran_splits gran_sites w_gran w_part; st() { echo "$(date '+%F %T') $*" >> gran_res/status; }
DES="ibex:22500 aes:15625 jpeg_cadb1021:90000 bp_be_tcad25:300000 ariane133_tcad25:1000000"
# 1. splits (KaHyPar k = 2..1024, same seeds as gran.jsonl) as stand-alone bases
for x in $DES; do n=${x%%:*}; a=${x##*:}
  [ -e gran_splits/${n}_k1024.die ] || python3 part_gran.py "$PWD" o3d_data/$n w_part cut_kKaHyPar_sea20.ini $a gran_splits >> gran_res/gran2.jsonl 2>> gran_res/err
  for lab in k2 k16 k128 k1024 placer; do b=gran_splits/${n}_$lab
    for e in bench ff macroin xy ioxy; do ln -sf ../o3d_data/$n.$e $b.$e; done
    [ $lab = placer ] && { ln -sf ../o3d_data/$n.die $b.die; ln -sf ../o3d_data/$n.iodie $b.iodie; }
  done
  [ -s gran_sites/$n.json ] || python3 gran_sites.py o3d_data/$n.bench 2000 gran_sites/$n.json
done
st "splits and sites ok"; touch gran_res/splits.done
# 2. stuck-at references: undivided design, whole-design sample
for x in $DES; do n=${x%%:*}; o=o3d_data/$n; g=$(( $(grep -c ' = ' $o.bench) / 19000 )); [ $g -lt 16 ] && g=16
  [ -e w_gran/ref_$n.done ] && continue
  python3 -I scale.py $o.bench --part file:${o}_flat.die --die 0 --workdir w_gran/ref_$n --faults 100000 \
    --conflict-limit 100000 --jobs 12 --groups $g > gran_res/ref_$n.jsonl 2> gran_res/ref_$n.err \
    && { touch w_gran/ref_$n.done; st "ref $n ok"; } || st "ref $n FAILED"
done
# 3. stuck-at die points
for x in $DES; do n=${x%%:*}; g=$(( $(grep -c ' = ' o3d_data/$n.bench) / 19000 )); [ $g -lt 16 ] && g=16
  for lab in k2 k16 k128 k1024 placer; do for d in 0 1; do k=${n}_${lab}_d$d; b=gran_splits/${n}_$lab
    [ -e w_gran/$k.done ] && continue
    python3 -I gran_filter.py $b.bench $b.die $d w_gran/ref_$n/sample.json w_gran/$k.sample.json > /dev/null 2>> gran_res/err \
    && python3 -I scale.py $b.bench --part file:$b.die --die $d --workdir w_gran/$k --q 16 --faults 100000 \
         --conflict-limit 100000 --jobs 12 --groups $g --obs-select structural --ff-chain --tap-budget 0.01 \
         --sample-atpg --faults-file w_gran/$k.sample.json >> gran_res/sa.jsonl 2> gran_res/$k.err \
    && python3 -I cmp_ceiling.py $b.bench w_gran/$k w_gran/ref_$n >> gran_res/sa_rel.jsonl 2>> gran_res/err \
    && { touch w_gran/$k.done; st "sa $k ok"; } || st "sa $k FAILED"
  done; done
done
touch gran_res/sa.done
