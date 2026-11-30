#!/usr/bin/env bash
# Repair every variant netlist of one design in parallel. Run inside the Nix shell from exp/timing.
# usage: repair_all.sh <design tag e.g. b20_k16> <target period ns>
set -u
tag=$1; per=$2
export PDKREF=~/.ciel/ciel/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref/sky130_fd_sc_hd
export LIB=$PDKREF/lib/sky130_fd_sc_hd__tt_025C_1v80.lib PERIOD=$per
mkdir -p chip_work/repair
for v in base ctl_mux ctl_tri obs_xor obs_buf reuse proposed; do echo $v; done | xargs -P 7 -I{} bash -c "
  NETLIST=chip_work/${tag}_{}.v LOADS=chip_work/${tag}_{}.loads.tcl timeout 3600 openroad -no_init -exit repair.tcl > chip_work/repair/${tag}_{}.log 2>&1
  pre=\$(grep -oP '^PRE_WNS \K\S+' chip_work/repair/${tag}_{}.log); post=\$(grep -oP '^POST_WNS \K\S+' chip_work/repair/${tag}_{}.log)
  area=\$(grep -oP 'Design area \K[\d.]+' chip_work/repair/${tag}_{}.log)
  echo \"{\\\"tag\\\": \\\"${tag}\\\", \\\"variant\\\": \\\"{}\\\", \\\"target_ns\\\": ${per}, \\\"pre_wns\\\": \${pre:-null}, \\\"post_wns\\\": \${post:-null}, \\\"area_um2\\\": \${area:-null}}\""
