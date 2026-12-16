#!/bin/bash
# (16 Dec) exp112: wait for the running final's climb.tsv row (aK2_eq_aK3_m__goal_360, by goal name from row R0), then stop
# memstage 3468153 and climb.py 3468147, kill its twee children by PID, and relaunch with -j 2 (abs/z9d5.sh).
cd /project/hintwork
CL=3468147; MS=3468153; G=aK2_eq_aK3_m__goal_360; R0=$1
until awk -F'\t' -v r=$R0 -v g=$G 'NR>=r && $1==g && $2=="final" {f=1} END {exit !f}' loops/Z9T_CL/climb.tsv; do
  kill -0 $CL 2>/dev/null || { echo "climber gone $(date '+%d %T')"; exit 1; }
  sleep 20
done
echo "row of $G $(date '+%d %T')"
echo "paused: $(ps -u $(id -u) -o ppid=,stat= | awk -v p=$CL '$1==p && $2 ~ /^T/' | wc -l)"
kill $MS; tail --pid=$MS -f /dev/null
KIDS=$(ps -u $(id -u) -o pid=,ppid= | awk -v p=$CL '$2==p {print $1}' | tr '\n' ' ')
kill $CL; tail --pid=$CL -f /dev/null
[ -n "$KIDS" ] && kill $KIDS 2>/dev/null
for k in $KIDS; do tail --pid=$k -f /dev/null; done
echo "stopped $(date '+%d %T'); killed $KIDS; orphans $(ps -u $(id -u) -o ppid=,comm= | awk '$1==1 && $2 ~ /twee/' | wc -l)"
bash abs/z9d5.sh
