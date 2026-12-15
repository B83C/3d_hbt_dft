#!/usr/bin/env bash
# Scale step 2: bp_quad re-split densely (placement checkerboard, resplit.py, about 0.107 cross-die signals per cell,
# keeps locality), tiled 4x (toward 500 k cross-die signals), stuck-at flow on die 0. From ~/tf/exp on wn1.
set -u; cd "$(dirname "$0")"
export PATH=$HOME/tf/quaigh/target/release:$HOME/research/quaigh/target/release:$PATH
mkdir -p fine4x; st() { echo "$(date '+%F %T') $*" >> fine4x/status; }
b=o3d_data/bp_quad_cadb0013; f=o3d_data/bpqfine
for e in bench macroin ff xy ioxy; do ln -sf $(readlink -f $b.$e) $f.$e; done
python3 -I resplit.py $b $f --target 0.107 > fine4x/resplit.log 2>&1 && st "resplit ok: $(tail -1 fine4x/resplit.log)" || { st "resplit FAILED"; exit 1; }
python3 -I tile_design.py $f 4 o3d_data/bpqfine4 5000000 2 > fine4x/tile.log 2>&1 && st "tile ok" || { st "tile FAILED"; exit 1; }
g=$(( $(grep -c ' = ' o3d_data/bpqfine4.bench) / 19000 ))
command time -f "%M KB %e s" -o fine4x/d0.time python3 -I scale.py o3d_data/bpqfine4.bench --part file:o3d_data/bpqfine4.die \
  --die 0 --workdir w_fine4x/d0 --q 16 --faults 100000 --conflict-limit 100000 --jobs 12 --groups $g \
  --obs-select structural --ff-chain --tap-budget 0.02 --sample-atpg > fine4x/d0.jsonl 2> fine4x/d0.err \
  && st "d0 ok: $(cat fine4x/d0.time)" || st "d0 FAILED: $(tail -n 1 fine4x/d0.err | cut -c1-150)"
touch fine4x/done
