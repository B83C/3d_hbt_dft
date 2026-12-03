#!/usr/bin/env bash
# Rerun on fs after the outbound-net fix (2026-12-03): sharing and guided observation (ITC99, ibex,
# aes), then the eleven Open3DBench placements. Waits for the ceiling runs. One batch at a time
# (user lawhy is throttled above 12 GB). Run from exp/ through fsnative.sh.
set -u
cd "$(dirname "$0")"
until [ -e scale_res/ceil.done ]; do sleep 60; done
OUT=night_res_fix ./overnight.sh share 8
OUT=night_res_fix ./overnight.sh obsgreedy 8
PREFIX=fix ./run_more_fs.sh
touch scale_res/fix_all.done
