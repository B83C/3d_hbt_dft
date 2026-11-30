#!/usr/bin/env bash
# Partial-instrumentation coverage sweep, graded with X for uncontrolled inputs. Run inside the
# Nix shell from exp/:  ./sweep_partial.sh
set -u
cd "$(dirname "$0")"
B=../benchmarks/I99T/i99t
mkdir -p partial_res
{
  for b in b17 b20 b21 b22; do echo "$b parts/${b}_k1024.txt k1024"; done
  for b in b20 b22; do echo "$b parts/${b}_k16.txt k16"; done
} | xargs -P 6 -L 1 bash -c '
  python3 -I partial_exp.py ../benchmarks/I99T/i99t/$0/$0_C.bench --part file:$1 --workdir w_partial/$0_$2 \
    > partial_res/$0_$2.jsonl 2> partial_res/$0_$2.err'
touch partial_res/done.flag
