# Test coverage of the tap-budget runs: share of the faults the undivided design detects (cmp_ceiling rel)
cd "$(dirname "$0")"; out=ceil_res/tb_vs_ceiling.jsonl; rm -f $out
for n in jpeg_cadb1021 bp_multi_tcad25 ariane133_tcad25 ariane136_tcad25 bp_tcad25 bp_quad_cadb0013; do for d in 0 1; do
  for t in ffc tb005 tb01 tb02; do
    python3 -I cmp_ceiling.py o3d_data/$n.bench w_scale/${t}_${n}_d$d w_scale/ceil_${n}_d$d >> $out 2>>ceil_res/tb_ceil.err
  done
done; done
touch ceil_res/tb_ceil.done
