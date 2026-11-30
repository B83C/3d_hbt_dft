#!/usr/bin/env bash
# Placed timing sweep. Run inside the Nix shell from exp/timing:  ./run_placed.sh
# Corners: tt (target 6 ns) and ss_100C_1v60 (target 12 ns). Writes placed_results.jsonl.
set -u
cd "$(dirname "$0")"
export PDKREF=$(ls -d ~/.ciel/ciel/sky130/versions/*/sky130A/libs.ref/sky130_fd_sc_hd | head -1)
mkdir -p placed_logs
jobs=placed_jobs.txt; : > $jobs
for b in b17 b20 b22; do for k in 16 1024; do
  for v in ${VARIANTS:-base ctl_mux ctl_tri obs_xor obs_buf reuse proposed proposed_small}; do
    echo "$b $k $v tt_025C_1v80 6.0" >> $jobs
    echo "$b $k $v ss_100C_1v60 12.0" >> $jobs
  done; done; done
xargs -P ${PAR:-8} -L 1 bash -c '
  b=$0; k=$1; v=$2; c=$3; per=$4; tag=${b}_k${k}_${v}_${c}
  LIB=$PDKREF/lib/sky130_fd_sc_hd__${c}.lib NETLIST=chip_work/${b}_k${k}_${v}.v \
  LOADS=chip_work/${b}_k${k}_${v}.loads.tcl PERIOD=$per \
    timeout 5400 openroad -no_init -exit placed.tcl > placed_logs/$tag.log 2>&1
  pl=$(grep -oP "^PLACED_WNS \K\S+" placed_logs/$tag.log); po=$(grep -oP "^POST_WNS \K\S+" placed_logs/$tag.log)
  ar=$(grep -oP "Design area \K[\d.]+" placed_logs/$tag.log)
  echo "{\"bench\": \"$b\", \"k\": $k, \"variant\": \"$v\", \"corner\": \"$c\", \"target_ns\": $per, \"placed_wns\": ${pl:-null}, \"post_wns\": ${po:-null}, \"area_um2\": ${ar:-null}}"
' < $jobs > ${OUT:-placed_results.jsonl}
touch placed_done.flag
