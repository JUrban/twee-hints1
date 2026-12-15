#!/bin/bash
# exp115 restart (15 Dec): CLS71 with --final-args-ab "--cp-renormalise-threshold 1000" (exp26's B arm) (abs/cls71z.sh; notes/2026-12-15-queue-renorm-long.md).
# Waits for the rows of the six oldest running finals by goal name, then stops memstage and climb.py and kills the young finals.
set -u
cd /project/hintwork
S=/home/mptp/.config/fc1dev/scratch; H=/project/twee/hints
CP=2914965; MS=3357990; R0=68330
GOALS="nsmr_to_aa1__goal_901 nsmr_to_aa1__goal_902 nsmr_to_aa1__goal_903 aa2_12__goal_355 aa3_45__goal_359 nsmr_to_aa1__goal_631"
echo "waiting for the rows of $GOALS from row $R0 ($(date '+%d %T'))"
done_rows() {
  awk -F'\t' -v r=$R0 -v g="$GOALS" 'BEGIN {n = split(g, a, " "); for (i = 1; i <= n; i++) w[a[i]] = 1}
    NR >= r && ($1 in w) && $2 == "final" {f[$1] = $4} NR >= r && ($1 in w) && $2 == "direct" {d[$1] = 1}
    END {c = 0; for (x in f) if (f[x] != "THM" || (x in d)) c++; print c}' loops/CLS71/climb.tsv
}
until [ $(done_rows) -ge 6 ] || ! kill -0 $CP 2>/dev/null; do sleep 5; done
T0=$(date +%s); until [ $(date +%s) -ge $((T0 + 20)) ]; do sleep 5; done
echo "rows written $(date '+%d %T'): $(done_rows) of 6"
awk -F'\t' -v r=$R0 'NR >= r && ($2 == "final" || $2 == "direct" || $2 == "chain") {print NR, $1, $2, $4, $6}' loops/CLS71/climb.tsv
[ "$(md5sum < $H/climb.py | cut -d' ' -f1)" = 1f90a9d91a55463f5b2aca12d74dd046 ] || { echo "climb.py changed: stop"; exit 1; }
kill $MS; tail --pid=$MS -f /dev/null; tail -1 loops/memstage.log
KIDS=$(ps -u $(id -u) -o pid=,ppid= | awk -v p=$CP '$2==p {print $1}' | tr '\n' ' ')
ps -u $(id -u) -o pid=,ppid=,stat=,times=,args= | awk -v p=$CP '$2==p {print $1, $3, $4, $6}' | sed 's|loops/CLS71/tmp/||'
ps -u $(id -u) -o pid=,ppid=,stat= | awk -v p=$CP '$2==p && $3 ~ /^T/ {print $1}' | while read k; do kill -CONT $k; done
R1=$(wc -l < loops/CLS71/climb.tsv)
kill $CP; tail --pid=$CP -f /dev/null
echo "climb.py $CP ended $(date '+%d %T'); climb.tsv rows $R1 -> $(wc -l < loops/CLS71/climb.tsv)"
[ -n "$KIDS" ] && kill $KIDS 2>/dev/null
for k in $KIDS; do tail --pid=$k -f /dev/null; done
echo "children ended $(date '+%d %T'); orphans: $(ps -u $(id -u) -o ppid=,comm= | awk '$1==1 && $2 ~ /twee/' | wc -l)"
python3 -I $H/exp/xferlist105.py sets/xfer110.re 66020 NONE sets/xfer115.re || exit 1
grep -v '^R1dist_to_aa1__' sets/xfer115.re > sets/xfer115first.re
wc -l sets/xfer109.map sets/xfer115.re sets/xfer115first.re
L0=$(wc -l < loops/CLS71.log); R2=$(wc -l < loops/CLS71/climb.tsv); echo "log line $((L0 + 1)) and climb.tsv row $((R2 + 1)) on"
FARGS="--cp-renormalise-threshold 1000" XFER=sets/xfer109.map TPOOL=4000 FIRST=sets/xfer115first.re RECLIMB=sets/xfer115.re EXCLUDE=sets/cls71f.excl J=8 FINAL=2560 FINAL_CPU=5200 MORE=1 CHANGED=0 TCLASS=40 TSUB=1 HEAP=12g setsid nohup bash abs/cls71z.sh > /dev/null 2>&1 < /dev/null &
echo "launched $(date '+%d %T')"
until NP=$(ps -u $(id -u) -o pid=,args= | awk '$2 ~ /python3/ && $3=="/project/twee/hints/climb.py" && $0 ~ /--xfer/ && $0 ~ /final-args-ab/ {print $1}'); [ -n "$NP" ]; do sleep 2; done
echo "new climb.py $NP"
setsid nohup python3 -I abs/memstage.py $NP 41 33 loops/memstage.log 5 > /dev/null 2>&1 < /dev/null &
until NM=$(ps -u $(id -u) -o pid=,args= | awk -v p=$NP '$4=="abs/memstage.py" && $5==p {print $1}'); [ -n "$NM" ]; do sleep 2; done
echo "new memstage $NM"
