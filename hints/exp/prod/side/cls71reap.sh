#!/bin/bash
# (27 Nov) cls71reap: a 7200 s CPU cap on CLS71's running 2,560 s finals (climb.py 284582 runs them at --max-cpu 25600,
# 10 x): the rung's 24 finals from climb.tsv row 45,275 proved 6, all within 3,692 s, and the 10 past 7,200 s none
# (15.3 of its 50.1 h past 7,200 s). The next CLS71 start takes the cap itself (cls71o.sh, --final-cpu). Only a final:
# --max-time 2560.0 with --no-proof on tmp/<t>.l.p whose last climb.tsv row is not "final ... THM" (that is its direct
# rerun, kept); listen reruns (no --no-proof, tmp/<t>.l.<x>.p) are kept. A killed final is a NO row to climb.py.
cd /project/hintwork
P=${1:-284582}; CAP=${CAP:-7200}; LOG=loops/CLS71reap.log
while kill -0 $P 2>/dev/null; do
  for c in $(ps -u $(id -u) -o pid=,ppid=,comm= | awk -v p=$P '$2==p && $3=="twee-e61m" {print $1}'); do
    a=$(tr '\0' ' ' < /proc/$c/cmdline 2>/dev/null) || continue
    case "$a" in *" --max-time 2560.0 "*) ;; *) continue ;; esac
    case "$a" in *" --no-proof "*) ;; *) continue ;; esac
    f=$(echo "$a" | awk '{print $2}')
    t=$(echo "$f" | sed -n 's#^loops/CLS71/tmp/\(.*\)\.l\.p$#\1#p')
    [ -n "$t" ] || continue
    s=$(ps -o times= -p $c 2>/dev/null | tr -d ' ')
    [ -n "$s" ] && [ "$s" -gt "$CAP" ] || continue
    last=$(awk -F'\t' -v t="$t" '$1==t {r=$2" "$4} END {print r}' loops/CLS71/climb.tsv)
    if [ "$last" = "final THM" ]; then continue; fi
    kill $c 2>/dev/null && echo "$(date '+%d %T') killed $c $t cpu ${s}s (last row: ${last:-none})" >> $LOG
  done
  sleep 60
done
echo "$(date '+%d %T') climb.py $P ended" >> $LOG
