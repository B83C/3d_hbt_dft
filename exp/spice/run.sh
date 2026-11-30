#!/usr/bin/env bash
# Run an ngspice deck from exp/spice with the sky130 PDK path substituted. usage: run.sh deck.sp
set -u
cd "$(dirname "$0")"
P=$(ls -d ~/.ciel/ciel/sky130/versions/*/sky130A | head -1)
sed "s|PDK|$P|g" "$1" > "/tmp/${1%.sp}.run.sp"
nix shell nixpkgs#ngspice --command ngspice -b "/tmp/${1%.sp}.run.sp" 2>&1 | grep -v -E "^(warning: unable|Note:|Warning: Model)" 
