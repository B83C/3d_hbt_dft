#!/usr/bin/env bash
# Scalable coverage run. usage: run_scale.sh <tag> <bench> <die file> <die> [extra args]. Run from exp/.
set -u
cd "$(dirname "$0")"
export PATH=~/research/dft/tools/quaigh/target/release:$PATH
tag=$1; bench=$2; part=$3; d=$4; shift 4
mkdir -p scale_res
python3 -I scale.py $bench --part file:$part --die $d --workdir w_scale/$tag "$@" > scale_res/$tag.jsonl 2> scale_res/$tag.err
rc=$?
[ $rc -eq 0 ] && touch scale_res/$tag.done
exit $rc
