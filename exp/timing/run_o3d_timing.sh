#!/usr/bin/env bash
# Timing cost of DFT variants on Open3DBench 3D placements. Run inside the Nix shell from exp/timing on wn.
set -u
cd "$(dirname "$0")"
export PLAT=~/Open3DBench/OpenROAD-3D/flow/platforms/nangate45_3D
D=~/dl/open3dbench/x/binaries/converted_output/default
S=~/Open3DBench/OpenROAD-3D/flow/designs/nangate45_3D
mkdir -p o3d_timing_logs
# loads in fF (NanGate45): TG injector ~0.5 (SPICE estimate), XOR2_X1 input 2.23
{
for spec in "ibex cadb1021/ibex.def ibex_core/ibex_core.sdc" "aes cadb1051/aes.def aes_cipher_top/aes_cipher_top.sdc"; do
  set -- $spec
  for v in ${VARIANTS:-base mux inj tap inj_tap mux_tap}; do echo "$1 $D/$2 $S/$3 $v"; done
done
} | xargs -P ${PAR:-6} -L 1 bash -c '
  log=o3d_timing_logs/$0_$3${TAG:-}.log
  INJ_FF=0.5 TAP_FF=2.23 DEF=$1 SDC=$2 VARIANT=$3 timeout ${TMO:-10800} openroad -no_init -exit o3d_timing.tcl > $log 2>&1
  g() { v=$(grep -oP "^$1 \K\S+" $log | tail -1); echo ${v:-null}; }
  echo "{\"design\": \"$0\", \"variant\": \"$3\", \"hbt\": $(g HBT_COUNT), \"period\": $(g PERIOD), \"wns\": $(g WNS), \"tns\": $(g TNS), \"min_period\": $(g MIN_PERIOD), \"crit_hbt\": $(g CRIT_HBT), \"crit_pins\": $(g CRIT_PINS), \"area_before\": $(g AREA_BEFORE), \"area_after\": $(g AREA_AFTER), \"repair\": \"${REPAIR:-0}\"}"
' > ${OUT:-o3d_timing.jsonl}
touch ${OUT:-o3d_timing.jsonl}.done
