cd "$(dirname "$0")"
out=ceil_res/die_vs_ceiling_regraded.jsonl; rm -f $out
for n in jpeg_cadb1021 bp_multi_tcad25 ariane133_tcad25 ariane136_tcad25 bp_tcad25 bp_quad_cadb0013; do for d in 0 1; do
  [ -d w_scale/ceil_${n}_d$d ] && python3 -I cmp_ceiling.py o3d_data/$n.bench w_scale/fix_${n}_d$d w_scale/ceil_${n}_d$d >> $out 2>>ceil_res/regrade_ceil.err
done; done
touch ceil_res/ceil_regrade.done
