#!/bin/bash
# exp105d restart (13 Dec): R1dist_to_aa1's goals last (0 of 37 at the 2,560 s rung: exp106 28, exp105b 9), the other originals
# first; aK2_eq_aK3_m's and ns_to_aa1_c's re-proved lemmas too when their validations have ended. Waits for the batch's rows.
set -u
cd /project/hintwork
S=/home/mptp/.config/fc1dev/scratch; X=$S/xfer105; H=/project/twee/hints
CP=2725379; MS=2725382; R0=65637
GOALS="R1dist_to_aa1__goal_648 R1dist_to_aa1__goal_663 R1dist_to_aa1__goal_629 R1dist_to_aa1__goal_638 R1dist_to_aa1__goal_669"
for k in 2725475 2725476 2725479 2725714 2725826; do tail --pid=$k -f /dev/null; done
echo "batch PIDs ended $(date '+%d %T')"
done_rows() {   # goals of GOALS with a final NO row, or a final THM row and a direct row, from R0 on
  awk -F'\t' -v r=$R0 -v g="$GOALS" 'BEGIN {n = split(g, a, " "); for (i = 1; i <= n; i++) w[a[i]] = 1}
    NR >= r && ($1 in w) && $2 == "final" {f[$1] = $4} NR >= r && ($1 in w) && $2 == "direct" {d[$1] = 1}
    END {c = 0; for (x in f) if (f[x] != "THM" || (x in d)) c++; print c}' loops/CLS71/climb.tsv
}
until [ $(done_rows) -ge 5 ] || ! kill -0 $CP 2>/dev/null; do sleep 5; done
T0=$(date +%s); until [ $(date +%s) -ge $((T0 + 20)) ]; do sleep 5; done
echo "rows written $(date '+%d %T'): $(done_rows) of 5"
awk -F'\t' -v r=$R0 'NR >= r && ($2 == "final" || $2 == "direct" || $2 == "chain") {print NR, $1, $2, $4, $6}' loops/CLS71/climb.tsv
[ "$(md5sum < $H/climb.py | cut -d' ' -f1)" = df82254a1303ce6ec32d117522f195e1 ] || { echo "climb.py changed: stop"; exit 1; }
kill $MS; tail --pid=$MS -f /dev/null; tail -2 loops/memstage.log
KIDS=$(ps -u $(id -u) -o pid=,ppid= | awk -v p=$CP '$2==p {print $1}' | tr '\n' ' ')
ps -u $(id -u) -o pid=,ppid=,stat=,times=,args= | awk -v p=$CP '$2==p {print $1, $3, $4, $6}' | sed 's|loops/CLS71/tmp/||'
ps -u $(id -u) -o pid=,ppid=,stat= | awk -v p=$CP '$2==p && $3 ~ /^T/ {print $1}' | while read k; do kill -CONT $k; done
kill $CP; tail --pid=$CP -f /dev/null
echo "climb.py $CP ended $(date '+%d %T')"
[ -n "$KIDS" ] && kill $KIDS 2>/dev/null
for k in $KIDS; do tail --pid=$k -f /dev/null; done
echo "children ended $(date '+%d %T'); orphans: $(ps -u $(id -u) -o ppid=,comm= | awk '$1==1 && $2 ~ /twee/' | wc -l)"
TR=$(ls -t loops/TRUSTNOW/t*.trusted | head -1); echo "trusted $TR"
cp sets/xfer105.map $S/xfer108.map.part
for T in aK2_eq_aK3_m ns_to_aa1_c; do
  if [ -s $X/${T}_k2_all/pilot.tsv ] && ! kill -0 $(cat $X/${T}_k2_all.pid) 2>/dev/null; then
    tail -1 $X/${T}_k2_all.log
    python3 -I $H/exp/xfer105.py lemmas $T $X/${T}_k2_all 30 $TR $X/${T}30 || exit 1
    python3 -I $H/exp/xferpool.py stage $T $X/${T}30.lemmas $X/${T}_k2_all loops/CLS71 $X/${T}pool || exit 1
    python3 -I $H/exp/xferpool.py install loops/CLS71 $X/${T}pool || exit 1
    cat $X/${T}pool.map >> $S/xfer108.map.part
  else
    echo "$T: validation not finished, left out"
  fi
done
mv $S/xfer108.map.part sets/xfer108.map
python3 -I $H/exp/xferlist105.py sets/xfer107.re $R0 NONE sets/xfer108.re || exit 1
grep -v '^R1dist_to_aa1__' sets/xfer108.re > sets/xfer108first.re
wc -l sets/xfer108.map sets/xfer108.re sets/xfer108first.re
L0=$(wc -l < loops/CLS71.log); R1=$(wc -l < loops/CLS71/climb.tsv); echo "log line $((L0 + 1)) and climb.tsv row $((R1 + 1)) on"
XFER=sets/xfer108.map TPOOL=4000 FIRST=sets/xfer108first.re RECLIMB=sets/xfer108.re EXCLUDE=sets/cls71f.excl J=5 FINAL=2560 FINAL_CPU=7200 MORE=1 CHANGED=0 TCLASS=40 TSUB=1 HEAP=12g setsid nohup bash abs/cls71y.sh > /dev/null 2>&1 < /dev/null &
echo "launched $(date '+%d %T')"
until NP=$(ps -u $(id -u) -o pid=,args= | awk '$2 ~ /python3/ && $3=="/project/twee/hints/climb.py" && $0 ~ /--xfer/ {print $1}'); [ -n "$NP" ]; do sleep 2; done
echo "new climb.py $NP"
setsid nohup python3 -I abs/memstage.py $NP 41 33 loops/memstage.log > /dev/null 2>&1 < /dev/null &
until NM=$(ps -u $(id -u) -o pid=,args= | awk -v p=$NP '$4=="abs/memstage.py" && $5==p {print $1}'); [ -n "$NM" ]; do sleep 2; done
echo "new memstage $NM"
