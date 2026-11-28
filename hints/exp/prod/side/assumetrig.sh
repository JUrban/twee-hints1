#!/bin/bash
# (28 Nov, the user: "yes, add the trigger") The assumption trigger. Every ${EVERY:-300} s exp/assumetrig.py lists
# the unsolved climber targets (loops/CLS71 and loops/CLQ83 used.tsv) with a sketch proof whose assumptions are all
# proved goals now (loops/UL/solved.tsv at the cycle's start); exp/condprove.py runs each with exactly those goals and
# the lemma goals the sketch used as lemma axioms (--sibs 0 --knn 0) and the sketch's steps as hints, ${TM:-60}
# abstract s, --proved, ${J:-2} threads; exp/condimport.py reruns and checks them into loops/ATR, merge.py merges into
# loops/UL. A target runs again only when its lemma set changes (cond/ATR/tried.tsv). Replay test (40 solved targets
# taken out of the context, notes/2026-11-28-assume-trigger.md): 40 proved, 40 imported. A cycle with targets keeps
# cond/ATR/c<k>.* (ctx, only, lemmas, hmap, waiting, log, import, merge, the condprove dir); every cycle logs a line in
# cond/ATR/log; cond/ATR/next.waiting is the latest list of targets waiting on unproved goals.
# Stops after a cycle when cond/ATR.stop exists.
cd /project/hintwork
mkdir -p cond/ATR
k=$(ls cond/ATR | grep -E '^c[0-9]+\.only$' | sed 's/^c//; s/\.only$//' | sort -n | tail -1); k=${k:-0}
echo "assumetrig start $(date '+%d %T') pid $$" >> cond/ATR/log
while [ ! -e cond/ATR.stop ]; do
  t0=$(date +%s)
  cut -f1 loops/UL/solved.tsv | sort -u > cond/ATR/next.ctx
  line=$(python3 /project/twee/hints/exp/assumetrig.py cond/ATR/next.ctx cond/ATR/next 2>&1 | tail -1)
  if [ -s cond/ATR/next.only ]; then
    k=$((k+1)); C=cond/ATR/c$k
    for x in ctx only lemmas hmap waiting; do mv cond/ATR/next.$x $C.$x; done
    python3 -u /project/twee/hints/exp/condprove.py $C --trusted $C.ctx --only $C.only --lemmas-file $C.lemmas \
      --hints-map $C.hmap --sibs 0 --knn 0 --time ${TM:-60} --proved -j ${J:-2} > $C.log 2>&1
    python3 /project/twee/hints/exp/condimport.py $C loops/ATR --trusted $C.ctx --time ${TM:-60} > $C.import 2>&1
    flock cond/merge.lock python3 /project/twee/hints/merge.py loops/UL loops/ATR > $C.merge 2>&1
    echo "c$k $(date '+%d %T') $line | THM $(grep -c -P '\tTHM\t' $C/results.tsv) | $(tail -1 $C.import) | $(tail -1 $C.merge)" >> cond/ATR/log
  else
    echo "- $(date '+%d %T') $line" >> cond/ATR/log
  fi
  while [ $(( $(date +%s) - t0 )) -lt ${EVERY:-300} ] && [ ! -e cond/ATR.stop ]; do sleep 20; done
done
echo "assumetrig stop $(date '+%d %T')" >> cond/ATR/log
