#!/usr/bin/env bash
# b19 large-design coverage in one piece, using the memory-fixed quaigh fork. Run from exp/ on g7.
set -u
cd "$(dirname "$0")"
export PATH=~/research/dft/tools/quaigh/target/release:$PATH
mkdir -p big_res
for pair in 1:1 1:0.75; do
  tag=${pair/:/_}
  python3 -I partial_exp.py ../benchmarks/I99T/i99t/b19/b19_C.bench --part file:parts/b19_k4096.txt \
    --select cone --pairs $pair --workdir w_big/b19_$tag > big_res/b19_fork_$tag.jsonl 2> big_res/b19_fork_$tag.err &
done
wait
touch big_res/b19_fork.done
