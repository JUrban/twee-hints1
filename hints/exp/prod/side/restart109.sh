#!/bin/bash
# exp107 restart (13 Dec): FINAL_CPU 5200, J=6; re-proved lemmas of ns_to_aa1_b, lra2aa, nsmr_to_aK1, aK2_eq_aK3_a too
set -u
cd /project/hintwork
S=/home/mptp/.config/fc1dev/scratch; X=$S/xfer105; H=/project/twee/hints
CP=2761413; MS=2761414; R0=65666
[ "$(md5sum < $H/climb.py | cut -d' ' -f1)" = df82254a1303ce6ec32d117522f195e1 ] || { echo "climb.py changed: stop"; exit 1; }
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
TR=$(ls -t loops/TRUSTNOW/t*.trusted | head -1); echo "trusted $TR"
cp sets/xfer108.map $S/xfer109.map.part
for T in ns_to_aa1_b lra2aa nsmr_to_aK1 aK2_eq_aK3_a; do
  if [ -s $X/${T}_k2_all/pilot.tsv ] && ! kill -0 $(cat $X/${T}_k2_all.pid) 2>/dev/null; then
    python3 -I $H/exp/xfer105.py lemmas $T $X/${T}_k2_all 30 $TR $X/${T}30 || exit 1
    python3 -I $H/exp/xferpool.py stage $T $X/${T}30.lemmas $X/${T}_k2_all loops/CLS71 $X/${T}pool || exit 1
    python3 -I $H/exp/xferpool.py install loops/CLS71 $X/${T}pool || exit 1
    cat $X/${T}pool.map >> $S/xfer109.map.part
  else
    echo "$T: validation not finished, left out"
  fi
done
mv $S/xfer109.map.part sets/xfer109.map
python3 -I $H/exp/xferlist105.py sets/xfer108.re $R0 NONE sets/xfer109.re || exit 1
grep -v '^R1dist_to_aa1__' sets/xfer109.re > sets/xfer109first.re
wc -l sets/xfer109.map sets/xfer109.re sets/xfer109first.re
L0=$(wc -l < loops/CLS71.log); R2=$(wc -l < loops/CLS71/climb.tsv); echo "log line $((L0 + 1)) and climb.tsv row $((R2 + 1)) on"
XFER=sets/xfer109.map TPOOL=4000 FIRST=sets/xfer109first.re RECLIMB=sets/xfer109.re EXCLUDE=sets/cls71f.excl J=6 FINAL=2560 FINAL_CPU=5200 MORE=1 CHANGED=0 TCLASS=40 TSUB=1 HEAP=12g setsid nohup bash abs/cls71y.sh > /dev/null 2>&1 < /dev/null &
echo "launched $(date '+%d %T')"
until NP=$(ps -u $(id -u) -o pid=,args= | awk '$2 ~ /python3/ && $3=="/project/twee/hints/climb.py" && $0 ~ /--xfer/ {print $1}'); [ -n "$NP" ]; do sleep 2; done
echo "new climb.py $NP"
setsid nohup python3 -I abs/memstage.py $NP 41 33 loops/memstage.log > /dev/null 2>&1 < /dev/null &
until NM=$(ps -u $(id -u) -o pid=,args= | awk -v p=$NP '$4=="abs/memstage.py" && $5==p {print $1}'); [ -n "$NM" ]; do sleep 2; done
echo "new memstage $NM"
