#!/usr/bin/env bash
# Granularity sweep, at-speed part (wn / wn1): undivided reference on the whole-design sites (--full, conflict
# limit 100k) and the at-speed recipe (rule 2 off, flip-flop D injectors, flip-flop-only sharing, launch-capable
# cells; 1 % budget) on each split's dies, same sites. usage: run_gtf.sh P design...   from ~/tf/exp (needs
# gran_splits/ and gran_sites/ from gran_prep_fs.sh). Rows gtf_res/*.jsonl, status gtf_res/status.
set -u; cd "$(dirname "$0")"
for q in $HOME/research/quaigh/target/release $HOME/tf/quaigh/target/release; do [ -x $q/quaigh ] && export PATH=$q:$PATH && break; done
P=$1; shift; mkdir -p gtf_res w_gtf
tasks() { for n in "$@"; do echo "$n|ref|0"; for lab in k2 k16 k128 k1024 placer; do for d in 0 1; do echo "$n|$lab|$d"; done; done; done; }
one() {
  IFS='|' read -r n lab d <<< "$1"
  if [ $lab = ref ]; then k=ref_$n; a="o3d_data/$n --full --limit 100000"
  else k=${n}_${lab}_d$d; a="gran_splits/${n}_$lab --die $d --tap-budget 0.01 --no-ff-chain --ffd-inject --share-ff-only --launch"; fi
  [ -e gtf_res/$k.done ] && return 0
  python3 -I tf_loc.py $a --sites-file gran_sites/$n.json --workdir w_gtf/$k > gtf_res/$k.jsonl 2> gtf_res/$k.err \
    && { touch gtf_res/$k.done; echo "$(date '+%F %T') $k ok" >> gtf_res/status; } \
    || echo "$(date '+%F %T') $k FAILED: $(tail -n 1 gtf_res/$k.err | cut -c1-120)" >> gtf_res/status
}
export -f one
tasks "$@" | xargs -P "$P" -I{} bash -c 'one "$@"' _ {}
