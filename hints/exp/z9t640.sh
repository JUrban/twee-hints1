#!/bin/bash
# (14 Dec; notes/2026-12-14-z9-tail.md "The 640 s rung") Z9T's climber, next rung of the time ladder: the 160 s finals stopped
# proving (0 of the last 23), so climb.py restarts in loops/Z9T_CL (its pools and climbs kept) with 640 s finals (CPU cap 6,400 s)
# on the loop's new stalled goals and, after them, one more final for each goal whose 160 s final failed (sets/z9t640.re,
# --reclimb-max 2). Otherwise as abs/z9t.sh. Waits for the running finals' climb.tsv rows (after their PIDs), kills the old
# climber and its children by PID, then starts the new one. z9t.sh still holds the old PID: stop the new one by hand at the end.
cd /project/hintwork
OLD=2950690; R0=$(wc -l < loops/Z9T_CL/climb.tsv)
KIDS0=$(ps -u $(id -u) -o pid=,ppid=,comm= | awk -v p=$OLD '$2==p && $3 ~ /twee/ {print $1}' | tr '\n' ' ')
NAMES=$(for k in $KIDS0; do ps -o args= -p $k | tr ' ' '\n' | grep '\.p$' | head -1 | sed 's|.*/||; s|\..*||'; done | tr '\n' ' ')
echo "waiting for $KIDS0 ($NAMES) $(date '+%d %T')"
for k in $KIDS0; do tail --pid=$k -f /dev/null; done
T0=$(date +%s); until [ $(date +%s) -ge $((T0 + 30)) ]; do sleep 5; done
echo "rows since $R0: $(tail -n +$((R0 + 1)) loops/Z9T_CL/climb.tsv | awk -F'\t' '$2=="final"' | cut -f1,4 | tr '\n' ' ')"
KIDS=$(ps -u $(id -u) -o pid=,ppid= | awk -v p=$OLD '$2==p {print $1}' | tr '\n' ' ')
kill $OLD; tail --pid=$OLD -f /dev/null; [ -n "$KIDS" ] && kill $KIDS 2>/dev/null
for k in $KIDS; do tail --pid=$k -f /dev/null; done
echo "old climber ended $(date '+%d %T'); orphans $(ps -u $(id -u) -o ppid=,comm= | awk '$1==1 && $2 ~ /twee/' | wc -l)"
L0=$(wc -l < loops/Z9T_CL.log); echo "log line $((L0 + 1)), climb.tsv row $(( $(wc -l < loops/Z9T_CL/climb.tsv) + 1 )) on"
GHCRTS=-M12g TWEE_PG_ARGS="--pg-threshold 0.25 --ground-joining-branch-limit 100" TWEE_LEMMA_EQN=1 \
setsid nohup python3 /project/twee/hints/climb.py sets/all loops/Z9T_CL --live loops/Z9T \
  --reclimb sets/z9t640.re --reclimb-max 2 \
  --true-class 40 --true-class-subset --final-cpu 6400 --final-only-ab --final-hints-ab --true-pool 2000 --true-ab \
  --refill --refill-failed 30 --listen 300 --listen-dist 100000 --listen-class 150 \
  --m 8 --knn 8 --theories 4 --theory-explore 2 --theory-lemmas 10 --updown --up-single --weaken 4 --chain --fill 3 \
  --min-sketch-steps 30 --runs 20 --sketch-time 5 --final-time 640 -j 4 --cpus 20 -- \
  --model --model-fixed /project/hintwork/models/rm4t.bin,/project/hintwork/models/rm4t.vocab --model-theory \
  --lemmas 30 --lemma-knn 400 --lemma-subsets --lemma-after --pool original --twee /project/bin/twee-pg61l --wall-factor 15 \
  --args="--abstract-time 2000 --no-eqhint-consider --conditional-encoding fresh" >> loops/Z9T_CL.log 2>&1 < /dev/null &
until NP=$(ps -u $(id -u) -o pid=,args= | awk '$2 ~ /python3/ && $3=="/project/twee/hints/climb.py" && $0 ~ /Z9T_CL/ && $0 ~ /z9t640/ {print $1}'); [ -n "$NP" ]; do sleep 2; done
echo "new climber $NP $(date '+%d %T')"
