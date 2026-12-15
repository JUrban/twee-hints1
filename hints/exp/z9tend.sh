#!/bin/bash
# (15 Dec; notes/2026-12-14-z9-tail.md) Stop Z9T's 640 s climber before its planned 19:56 end, for the diversity pass on
# production's unsolved goals: wait for a climb.tsv final row (from the start row on) of each final running now, by goal name;
# then kill climb.py and its children by PID and check for orphans. Finals started meanwhile are lost young.
cd /project/hintwork
CL=3174731; R0=$(wc -l < loops/Z9T_CL/climb.tsv)
ps -o args= -p $CL | grep -q "climb.py sets/all loops/Z9T_CL" || { echo "not the Z9T climber"; exit 1; }
GOALS=$(ps -u $(id -u) -o ppid=,args= | awk -v p=$CL '$1==p && $2 ~ /twee/' | tr ' ' '\n' | grep '\.l\.p$' | sed 's|.*/||; s|\.l\.p$||' | sort -u)
echo "row $R0 on; waiting for finals of: $(echo $GOALS | tr '\n' ' ') ($(date '+%d %T'))"
done_all() { for g in $GOALS; do tail -n +$((R0 + 1)) loops/Z9T_CL/climb.tsv | awk -F'\t' -v g=$g '$1==g && $2=="final"' | grep -q . || return 1; done; return 0; }
until done_all || ! kill -0 $CL 2>/dev/null; do sleep 20; done
for g in $GOALS; do tail -n +$((R0 + 1)) loops/Z9T_CL/climb.tsv | awk -F'\t' -v g=$g '$1==g && $2=="final" {print g, $4, $6}'; done
KIDS=$(ps -u $(id -u) -o pid=,ppid= | awk -v p=$CL '$2==p {print $1}' | tr '\n' ' ')
kill $CL; tail --pid=$CL -f /dev/null; [ -n "$KIDS" ] && kill $KIDS 2>/dev/null
for k in $KIDS; do tail --pid=$k -f /dev/null; done
echo "climber ended $(date '+%d %T'); killed young: $KIDS; orphans $(ps -u $(id -u) -o ppid=,comm= | awk '$1==1 && $2 ~ /twee/' | wc -l); rows $(wc -l < loops/Z9T_CL/climb.tsv)"
