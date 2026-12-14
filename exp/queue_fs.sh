#!/usr/bin/env bash
# One job at a time on fs: wait for partition stage A, then partition stage A2. (At-speed runs moved to wn1.)
cd "$(dirname "$0")"
until [ -e part_res/stageA.done ]; do sleep 60; done
./run_part2_fs.sh
