cd "$(dirname "$0")"
for w in "$@"; do python3 -I regrade.py w_scale/$w 12 >> scale_res/regrade.jsonl 2>> scale_res/regrade.err; done
touch scale_res/regrade.done
