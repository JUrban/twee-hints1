#!/bin/bash
# exp105c restart: the climber with nslm_to_aa1's and nsmr_to_aa1's re-proved lemmas too, at the next batch end (13 Dec)
set -u
cd /project/hintwork
S=/home/mptp/.config/fc1dev/scratch; X=$S/xfer105; H=/project/twee/hints
CP=2677414; MS=2683880
for k in 2688924 2690968 2691093 2691119 2691159; do tail --pid=$k -f /dev/null; done
echo "batch ended $(date '+%d %T')"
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
wc -l loops/CLS71/true_pool.tsv loops/CLS71/fillprem.tsv
for T in nslm_to_aa1 nsmr_to_aa1; do
  python3 -I $H/exp/xferpool.py stage $T $X/${T}30.lemmas $X/${T}_k2_all loops/CLS71 $X/${T}pool || exit 1
  python3 -I $H/exp/xferpool.py install loops/CLS71 $X/${T}pool || exit 1
done
wc -l loops/CLS71/true_pool.tsv loops/CLS71/fillprem.tsv
cat sets/xfer105R1.map $X/nslm_to_aa1pool.map $X/nsmr_to_aa1pool.map > sets/xfer105.map.new && mv sets/xfer105.map.new sets/xfer105.map
python3 -I $H/exp/xferlist105.py sets/xfer106.re 65580 NONE sets/xfer107.re || exit 1
grep '^R1dist_to_aa1__' sets/xfer107.re > sets/xfer107first.re
wc -l sets/xfer105.map sets/xfer107.re sets/xfer107first.re
L0=$(wc -l < loops/CLS71.log); R0=$(wc -l < loops/CLS71/climb.tsv); echo "log line $((L0 + 1)) and climb.tsv row $((R0 + 1)) on"
XFER=sets/xfer105.map TPOOL=4000 FIRST=sets/xfer107first.re RECLIMB=sets/xfer107.re EXCLUDE=sets/cls71f.excl J=5 FINAL=2560 FINAL_CPU=7200 MORE=1 CHANGED=0 TCLASS=40 TSUB=1 HEAP=12g setsid nohup bash abs/cls71y.sh > /dev/null 2>&1 < /dev/null &
echo "launched $(date '+%d %T')"
until NP=$(ps -u $(id -u) -o pid=,args= | awk '$2 ~ /python3/ && $3=="/project/twee/hints/climb.py" && $0 ~ /--xfer/ {print $1}'); [ -n "$NP" ]; do sleep 2; done
echo "new climb.py $NP"
setsid nohup python3 -I abs/memstage.py $NP 41 33 loops/memstage.log > /dev/null 2>&1 < /dev/null &
until NM=$(ps -u $(id -u) -o pid=,args= | awk -v p=$NP '$4=="abs/memstage.py" && $5==p {print $1}'); [ -n "$NM" ]; do sleep 2; done
echo "new memstage $NM"
