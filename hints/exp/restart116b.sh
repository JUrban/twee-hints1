#!/bin/bash
# (16 Dec 12:52, restart116b) restart116 counted sets/cls71f.excl's 9 goals as left to start, which CLS71 never runs: never 0.
# (16 Dec) CLS71's next run (abs/cls71aa.sh; notes/2026-12-15-queue-renorm-long.md, "The next run"): when xfer115's list has
# no goal left to start, wait for the rows of the finals past 2,600 s CPU (by goal name), stop memstage and climb.py, kill
# the young finals, write the round list (all unsolved goals outside sets/cls71f.excl) and its first list (xfer115's goals
# still without a final), and launch with never-renormalise in every final (FALL) and --reclimb-rounds.
set -u
cd /project/hintwork
H=/project/twee/hints
CP=3424397; MS=3434222; RS=68372; MD5=$1
left() {
  python3 -I - <<'PY'
import subprocess
L = open('sets/xfer115.re').read().split()
fin = {w[0] for w in (l.split('\t', 3) for l in open('loops/CLS71/climb.tsv').readlines()[68371:]) if len(w) > 1 and w[1] == 'final'}
S = {l.split('\t')[0] for l in open('loops/UL/solved.tsv')}
S |= set(open('sets/cls71f.excl').read().split())   # (16 Dec 12:52) CLS71 never runs these
out = subprocess.run(['ps', '-u', subprocess.run(['id', '-u'], capture_output=True, text=True).stdout.strip(), '-o', 'ppid=,args='],
                     capture_output=True, text=True).stdout
run = {x.rsplit('/', 1)[-1].split('.')[0] for l in out.splitlines() if l.split()[:1] == ['3424397'] for x in l.split() if x.endswith('.p')}
print(sum(1 for g in L if g not in fin and g not in S and g not in run))
PY
}
echo "waiting for xfer115's list to have no goal left to start ($(date '+%d %T'))"
until [ "$(left)" = 0 ] || ! kill -0 $CP 2>/dev/null; do sleep 60; done
kill -0 $CP 2>/dev/null || { echo "climber gone $(date '+%d %T')"; exit 1; }
echo "nothing left to start $(date '+%d %T')"
R0=$(( $(wc -l < loops/CLS71/climb.tsv) + 1 ))
OLD=$(ps -u $(id -u) -o ppid=,times=,args= | awk -v p=$CP '$1==p && $2 >= 2600' | tr ' ' '\n' | grep '\.l\.p$' | sed 's|.*/||; s|\.l\.p$||' | sort -u | tr '\n' ' ')
N=$(echo $OLD | wc -w)
echo "finals past 2,600 s CPU: $N: $OLD (rows from $R0)"
done_rows() {
  awk -F'\t' -v r=$R0 -v g="$OLD" 'BEGIN {n = split(g, a, " "); for (i = 1; i <= n; i++) w[a[i]] = 1}
    NR >= r && ($1 in w) && $2 == "final" {f[$1] = $4} NR >= r && ($1 in w) && $2 == "direct" {d[$1] = 1}
    END {c = 0; for (x in f) if (f[x] != "THM" || (x in d)) c++; print c}' loops/CLS71/climb.tsv
}
until [ $(done_rows) -ge $N ] || ! kill -0 $CP 2>/dev/null; do sleep 10; done
echo "rows written $(date '+%d %T'): $(done_rows) of $N"
awk -F'\t' -v r=$R0 'NR >= r && ($2 == "final" || $2 == "direct" || $2 == "chain") {print NR, $1, $2, $4, $6}' loops/CLS71/climb.tsv
[ "$(md5sum < $H/climb.py | cut -d' ' -f1)" = "$MD5" ] || { echo "climb.py changed since the check: stop"; exit 1; }
kill $MS; tail --pid=$MS -f /dev/null; tail -1 loops/memstage.log
KIDS=$(ps -u $(id -u) -o pid=,ppid= | awk -v p=$CP '$2==p {print $1}' | tr '\n' ' ')
ps -u $(id -u) -o pid=,ppid=,stat=,times=,args= | awk -v p=$CP '$2==p {print $1, $3, $4, $NF}' | sed 's|loops/CLS71/tmp/||'
ps -u $(id -u) -o pid=,ppid=,stat= | awk -v p=$CP '$2==p && $3 ~ /^T/ {print $1}' | while read k; do kill -CONT $k; done
R1=$(wc -l < loops/CLS71/climb.tsv)
kill $CP; tail --pid=$CP -f /dev/null
echo "climb.py $CP ended $(date '+%d %T'); climb.tsv rows $R1 -> $(wc -l < loops/CLS71/climb.tsv)"
[ -n "$KIDS" ] && kill $KIDS 2>/dev/null
for k in $KIDS; do tail --pid=$k -f /dev/null; done
echo "children ended $(date '+%d %T'); orphans: $(ps -u $(id -u) -o ppid=,comm= | awk '$1==1 && $2 ~ /twee/' | wc -l)"
python3 -I $H/exp/roundlist116.py sets/cls71rounds.re sets/cls71roundsfirst.re || exit 1
L0=$(wc -l < loops/CLS71.log); R2=$(wc -l < loops/CLS71/climb.tsv); echo "log line $((L0 + 1)) and climb.tsv row $((R2 + 1)) on"
FALL="--cp-renormalise-threshold 1000" ROUNDS=1 XFER=sets/xfer109.map TPOOL=4000 FIRST=sets/cls71roundsfirst.re RECLIMB=sets/cls71rounds.re EXCLUDE=sets/cls71f.excl J=8 FINAL=2560 FINAL_CPU=5200 MORE=1 CHANGED=0 TCLASS=40 TSUB=1 HEAP=12g setsid nohup bash abs/cls71aa.sh > /dev/null 2>&1 < /dev/null &
echo "launched $(date '+%d %T')"
until NP=$(ps -u $(id -u) -o pid=,args= | awk '$2 ~ /python3/ && $3=="/project/twee/hints/climb.py" && $0 ~ /reclimb-rounds/ && $0 ~ /loops\/CLS71 / {print $1}'); [ -n "$NP" ]; do sleep 2; done
echo "new climb.py $NP"
setsid nohup python3 -I abs/memstage.py $NP 41 39 loops/memstage.log 5 > /dev/null 2>&1 < /dev/null &
until NM=$(ps -u $(id -u) -o pid=,args= | awk -v p=$NP '$4=="abs/memstage.py" && $5==p {print $1}'); [ -n "$NM" ]; do sleep 2; done
echo "new memstage $NM"
