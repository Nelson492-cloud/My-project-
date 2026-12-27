#!/bin/bash
# Render 16 chunks, 4 at a time; finished chunks (marked .done) are skipped, so the script can be rerun after an interruption.
cd "$(dirname "$0")/.."
N=$(python3 -c "import json;T=json.load(open('analysis/timeline.json'));print(round((T[-1]['t']+T[-1]['dur'])*30))")
K=16
job(){ k=$1; a=$((N*k/K)); b=$((N*(k+1)/K)); f=chunks/c$(printf %02d $k).mp4
  [ -f $f.done ] && return; python3 -I scripts/render.py $a $b $f 2 > chunks/c$k.log 2>&1 && touch $f.done; }
for k in $(seq 0 $((K-1))); do job $k & while [ $(jobs -r | wc -l) -ge 4 ]; do sleep 5; done; done; wait
ls chunks/*.done | wc -l
