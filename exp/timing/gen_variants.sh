#!/usr/bin/env bash
# Generate mapped, partitioned DFT-variant netlists (and unplaced STA rows) for several designs.
# Run on a machine with the KaHyPar venv, from exp/timing:  ./gen_variants.sh b17 b20 b22
set -u
cd "$(dirname "$0")"
LIB=$(ls ~/.ciel/ciel/sky130/versions/*/sky130A/libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib | head -1)
for b in "$@"; do
  ./g7run.sh "~/research/dft/.venv/bin/python -I chip_sta.py ../../benchmarks/I99T/i99t/$b/$b.bench --lib $LIB --config ../cut_kKaHyPar_sea20.ini --ks 16,1024 > chip_$b.jsonl"
done
