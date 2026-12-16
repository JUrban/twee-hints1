#!/bin/bash
# (16 Dec, launched 15:36:41 as PID 3585964) exp112 -> z9d6: wait for lraa2a__goal_100's final row (Z9T_CL climb.tsv from row R0), check climb.py's md5, stop
# memstage 3516590 and climb.py 3516584, kill its twee children by PID, write sets/z9d117first.re (the young finals killed) and run
# abs/z9d6.sh (never renormalise in finals).
cd /project/hintwork
CL=3516584; MS=3516590; G=lraa2a__goal_100; R0=$1; MD5=$2
until awk -F'\t' -v r=$R0 -v g=$G 'NR>=r && $1==g && $2=="final" {f=1} END {exit !f}' loops/Z9T_CL/climb.tsv; do
  kill -0 $CL 2>/dev/null || { echo "climber gone $(date '+%d %T')"; exit 1; }
  sleep 20
done
echo "row of $G $(date '+%d %T')"
awk -F'\t' -v r=$R0 'NR>=r && ($2=="final" || $2=="direct") {print NR, $1, $2, $4, $6}' loops/Z9T_CL/climb.tsv
[ "$(md5sum < /project/twee/hints/climb.py | cut -d' ' -f1)" = "$MD5" ] || { echo "climb.py changed: stop"; exit 1; }
echo "paused: $(ps -u $(id -u) -o ppid=,stat= | awk -v p=$CL '$1==p && $2 ~ /^T/' | wc -l)"
kill $MS; tail --pid=$MS -f /dev/null
ps -u $(id -u) -o pid=,ppid=,stat= | awk -v p=$CL '$2==p && $3 ~ /^T/ {print $1}' | while read k; do kill -CONT $k; done
KIDS=$(ps -u $(id -u) -o pid=,ppid= | awk -v p=$CL '$2==p {print $1}' | tr '\n' ' ')
YOUNG=$(ps -u $(id -u) -o ppid=,args= | awk -v p=$CL '$1==p && $0 ~ /--max-cpu 5200/' | tr ' ' '\n' | grep '\.p$' | sed 's|.*/||; s|\.l\.p$||; s|\.p$||' | sort -u)
ps -u $(id -u) -o pid=,ppid=,times=,args= | awk -v p=$CL '$2==p {n=""; for (i=4; i<=NF; i++) if ($i ~ /\.p$/) n=$i; print $1, $3, n}' | sed 's|loops/Z9T_CL/tmp/||'
R1=$(wc -l < loops/Z9T_CL/climb.tsv)
kill $CL; tail --pid=$CL -f /dev/null
echo "climb.py $CL ended $(date '+%d %T'); climb.tsv rows $R1 -> $(wc -l < loops/Z9T_CL/climb.tsv)"
[ -n "$KIDS" ] && kill $KIDS 2>/dev/null
for k in $KIDS; do tail --pid=$k -f /dev/null; done
echo "stopped $(date '+%d %T'); killed $KIDS; orphans $(ps -u $(id -u) -o ppid=,comm= | awk '$1==1 && $2 ~ /twee/' | wc -l)"
printf '%s\n' $YOUNG > sets/z9d117first.re.new; mv sets/z9d117first.re.new sets/z9d117first.re
echo "sets/z9d117first.re: $(tr '\n' ' ' < sets/z9d117first.re)"
bash abs/z9d6.sh
