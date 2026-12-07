# Re-convert each DEF into o3d_conv/ to get <design>.macroin; the bench must match the one in use.
cd "$(dirname "$0")"; mkdir -p o3d_conv; L=o3d_data/NangateOpenCellLibrary_typical.lib
for x in cadb1021/jpeg tcad25/bp_fe tcad25/bp_be cadb1021/swerv tcad25/swerv_wrapper tcad25/bp_multi tcad25/ariane133 \
         tcad25/ariane136 tcad25/bp cadb0013/bp_quad local/ibex local/aes; do
  p=${x%%/*}; d=${x##*/}
  if [ $p = local ]; then n=$d; f=o3d_data/$d.def; else n=${d}_$p; f=o3d_def/$x.def; fi
  python3 -I def2bench.py $f $L o3d_conv/$n > o3d_conv/$n.log 2>&1
  if cmp -s <(tail -n +2 o3d_conv/$n.bench) <(tail -n +2 o3d_data/$n.bench); then
    cp o3d_conv/$n.macroin o3d_data/; echo "$n same bench, macroin $(wc -l < o3d_conv/$n.macroin)"
  else echo "$n BENCH DIFFERS"; fi
  rm -f o3d_conv/$n.bench o3d_conv/$n.xy o3d_conv/$n.ioxy
done
