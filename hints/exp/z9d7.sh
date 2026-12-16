#!/bin/bash
# (15 Dec, exp112; notes/2026-12-15-z9-context.md) After abs/z9tend.sh has stopped Z9T's 640 s climber (3174731): climb.py
# in loops/Z9T_CL again (live dir loops/Z9T, pools and climbs kept), now on production's unsolved goals only
# (--list-only sets/z9d112.re, exp/z9dlist.py's order), with CLS71's rung: 2,560 s finals, CPU cap 5,200 s, one more final
# each (--reclimb-more 1); J=3. A second memstage (43/36 GB, 5 s) pauses its own finals only above CLS71's 41 GB line.
cd /project/hintwork
# (16 Dec, z9d7; run by abs/restart118.sh) z9d6 with -j 1 again: with both climbers' finals in step after CLS71's round start and production's cascade awake, memstage kept 3-4 of the ten finals stopped (17:52: twee 42.2 GB, 7.2 CPUs used); exp112 ran -j 1 with no pause 00:22-06:24. First list sets/z9d118first.re (the young finals the restart kills).
# (16 Dec, z9d6; run by restart117 from 15:36:41) z9d5 plus --final-args "--cp-renormalise-threshold 1000": never renormalise in its finals and direct runs, as CLS71 since 13:25:50 (paired replay 2: its own final of TLRproperties_2 384 renormalising THM at 5,190 s, without in 637 s); --reclimb-first sets/z9d117first.re (the young final the restart kills).
# (16 Dec, z9d5) z9d4 with -j 2: memstage has paused nothing since 16 Dec 00:23 (twee total about 33 GB at most with 9 finals), so a second exp112 final fits; its memstage (38/36) pauses its own finals before CLS71's (41/39).
# (16 Dec 00:22:57) z9d4: z9d3 plus --listen-solved loops/UL (climb.py): its finals do not listen to goals production has; from 20:23 to 00:22 its one slot went to reruns of R1dist_to_aa1 602, 612, 473 (FAILED at 5,196 s) and 475, all production's
L0=$(wc -l < loops/Z9T_CL.log); echo "log line $((L0 + 1)), climb.tsv row $(( $(wc -l < loops/Z9T_CL/climb.tsv) + 1 )) on $(date '+%d %T')"
GHCRTS=-M12g TWEE_PG_ARGS="--pg-threshold 0.25 --ground-joining-branch-limit 100" TWEE_LEMMA_EQN=1 \
setsid nohup python3 /project/twee/hints/climb.py sets/all loops/Z9T_CL --live loops/Z9T \
  --reclimb sets/z9d112.re --reclimb-first sets/z9d118first.re --reclimb-max 99 --reclimb-more 1 --reclimb-changed 0 --list-only --listen-solved loops/UL --exclude sets/cls71f.excl \
  --true-class 40 --true-class-subset --final-cpu 5200 --final-args "--cp-renormalise-threshold 1000" --final-only-ab --final-hints-ab --true-pool 2000 --true-ab \
  --refill --refill-failed 30 --listen 300 --listen-dist 100000 --listen-class 150 \
  --m 8 --knn 8 --theories 4 --theory-explore 2 --theory-lemmas 10 --updown --up-single --weaken 4 --chain --fill 3 \
  --min-sketch-steps 30 --runs 20 --sketch-time 5 --final-time 2560 -j 1 --cpus 20 -- \
  --model --model-fixed /project/hintwork/models/rm4t.bin,/project/hintwork/models/rm4t.vocab --model-theory \
  --lemmas 30 --lemma-knn 400 --lemma-subsets --lemma-after --pool original --twee /project/bin/twee-pg61l --wall-factor 15 \
  --args="--abstract-time 2000 --no-eqhint-consider --conditional-encoding fresh" >> loops/Z9T_CL.log 2>&1 < /dev/null &
until NP=$(ps -u $(id -u) -o pid=,args= | awk '$2 ~ /python3/ && $3=="/project/twee/hints/climb.py" && $0 ~ /Z9T_CL/ && $0 ~ /z9d118first/ {print $1}'); [ -n "$NP" ]; do sleep 2; done
echo "new climber $NP $(date '+%d %T')"
setsid nohup python3 -I abs/memstage.py $NP 38 36 loops/memstage-z9d.log 5 > /dev/null 2>&1 < /dev/null &
echo "memstage $! for $NP"
