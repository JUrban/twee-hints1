#!/bin/bash
# (15 Dec, exp112; notes/2026-12-15-z9-context.md) After abs/z9tend.sh has stopped Z9T's 640 s climber (3174731): climb.py
# in loops/Z9T_CL again (live dir loops/Z9T, pools and climbs kept), now on production's unsolved goals only
# (--list-only sets/z9d112.re, exp/z9dlist.py's order), with CLS71's rung: 2,560 s finals, CPU cap 5,200 s, one more final
# each (--reclimb-more 1); J=3. A second memstage (43/36 GB, 5 s) pauses its own finals only above CLS71's 41 GB line.
cd /project/hintwork
# (15 Dec 20:23:01) z9d3: z9d2 with -j 1 and its memstage at 38/36 GB (below CLS71's 41/39, so its one final pauses first): 11 finals late in their runs need about 50 GB (4-5.5 GB each), and at 20:22 seven of CLS71's eight were stopped (notes/2026-12-13-final-cap.md)
L0=$(wc -l < loops/Z9T_CL.log); echo "log line $((L0 + 1)), climb.tsv row $(( $(wc -l < loops/Z9T_CL/climb.tsv) + 1 )) on $(date '+%d %T')"
GHCRTS=-M12g TWEE_PG_ARGS="--pg-threshold 0.25 --ground-joining-branch-limit 100" TWEE_LEMMA_EQN=1 \
setsid nohup python3 /project/twee/hints/climb.py sets/all loops/Z9T_CL --live loops/Z9T \
  --reclimb sets/z9d112.re --reclimb-first sets/z9d112first.re --reclimb-max 99 --reclimb-more 1 --reclimb-changed 0 --list-only --exclude sets/cls71f.excl \
  --true-class 40 --true-class-subset --final-cpu 5200 --final-only-ab --final-hints-ab --true-pool 2000 --true-ab \
  --refill --refill-failed 30 --listen 300 --listen-dist 100000 --listen-class 150 \
  --m 8 --knn 8 --theories 4 --theory-explore 2 --theory-lemmas 10 --updown --up-single --weaken 4 --chain --fill 3 \
  --min-sketch-steps 30 --runs 20 --sketch-time 5 --final-time 2560 -j 1 --cpus 20 -- \
  --model --model-fixed /project/hintwork/models/rm4t.bin,/project/hintwork/models/rm4t.vocab --model-theory \
  --lemmas 30 --lemma-knn 400 --lemma-subsets --lemma-after --pool original --twee /project/bin/twee-pg61l --wall-factor 15 \
  --args="--abstract-time 2000 --no-eqhint-consider --conditional-encoding fresh" >> loops/Z9T_CL.log 2>&1 < /dev/null &
until NP=$(ps -u $(id -u) -o pid=,args= | awk '$2 ~ /python3/ && $3=="/project/twee/hints/climb.py" && $0 ~ /Z9T_CL/ && $0 ~ /z9d112first/ {print $1}'); [ -n "$NP" ]; do sleep 2; done
echo "new climber $NP $(date '+%d %T')"
setsid nohup python3 -I abs/memstage.py $NP 38 36 loops/memstage-z9d.log 5 > /dev/null 2>&1 < /dev/null &
echo "memstage $! for $NP"
