#!/usr/bin/env bash
cd ~/research/dft/exp
B=../benchmarks/I99T/i99t
M=full,none,obs,ctl,xor8,xor32,share8,share32,both8
for s in 64 256 1024; do
  nohup python3 -I prebond_exp.py $B/b14/b14_C.bench --sizes $s --modes $M --workdir w_b14_$s > r_b14_$s.jsonl 2> e_b14_$s.log &
done
for s in 256 1024; do
  nohup python3 -I prebond_exp.py $B/b17/b17_C.bench --sizes $s --modes $M --workdir w_b17_$s > r_b17_$s.jsonl 2> e_b17_$s.log &
done
wait
echo ALLDONE > done.flag
