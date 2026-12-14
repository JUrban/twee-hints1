#!/bin/bash
# (14 Dec) Smoke test for Z9T (notes/2026-12-14-z9-tail.md): abs/rst_smoke.sh's two parts on sets/smoke487 with today's
# loop.py (19 commits since Z9), and the second part with the climber beside it (climb.py --live on the loop dir, no
# lists, no production dirs), as Z9T will run it. Dirs loops/RST3, loops/RST3_CL. Checks: the continuation runs no
# solved goal again; the climber finds stalled goals, writes climb.tsv rows and its real proofs reach the loop's solved.tsv.
cd /project/hintwork
[ -e loops/RST3 ] && { echo "loops/RST3 exists"; exit 1; }
sed "s|^H=.*|H=/project/twee/hints|" /project/twee/hints/solve_new.sh > loops/RST3.solve_new.sh
SCHED= XEVERY=300 LOOPARGS="--knn-refresh 120" bash loops/RST3.solve_new.sh sets/smoke487 loops/EMPTY loops/RST3 2 0.05 > loops/RST3.out 2>&1 &
S=$!
until P=$(ps -u $(id -u) -o pid=,args= | awk '$2 ~ /python3/ && $3=="-u" && $4 ~ /loop.py$/ && $5=="sets/smoke487" && $6=="loops/RST3" {print $1}'); [ -n "$P" ]; do sleep 1; done
tr '\0' '\n' < /proc/$P/cmdline > loops/RST3.cmd
wait $S
echo "first part done $(date '+%d %T'): $(wc -l < loops/RST3/solved.tsv) solved, $(wc -l < loops/RST3/r1/results.tsv) rows" >> loops/RST3.pids
cp loops/RST3/config.json loops/RST3.config0.json; cp loops/RST3/solved.tsv loops/RST3.solved0.tsv
mapfile -t A < loops/RST3.cmd
C=(); skip=0; for x in "${A[@]}"; do [ $skip = 1 ] && { skip=0; continue; }; [ "$x" = --init ] && { skip=1; continue; }; C+=("$x"); done
export TWEE_PG_ARGS="--pg-threshold 0.25 --ground-joining-branch-limit 100"
"${C[@]}" --cascade-continue --cascade-hours 0.25 > loops/RST3.log2 2>&1 &
LOOP=$!
T0=$(date +%s); until [ $(date +%s) -ge $((T0 + 60)) ]; do sleep 5; done
mkdir -p loops/RST3_CL
GHCRTS=-M12g TWEE_LEMMA_EQN=1 python3 /project/twee/hints/climb.py sets/all loops/RST3_CL --live loops/RST3 \
  --true-class 40 --true-class-subset --final-cpu 1600 --final-only-ab --final-hints-ab --true-pool 2000 --true-ab --refill \
  --refill-failed 30 --listen 300 --listen-dist 100000 --listen-class 150 \
  --m 8 --knn 8 --theories 4 --theory-explore 2 --theory-lemmas 10 --updown --up-single --weaken 4 --chain --fill 3 \
  --min-sketch-steps 30 --runs 20 --sketch-time 5 --final-time 20 -j 2 --cpus 40 -- \
  --model --model-fixed /project/hintwork/models/rm4t.bin,/project/hintwork/models/rm4t.vocab --model-theory \
  --lemmas 30 --lemma-knn 400 --lemma-subsets --lemma-after --pool original --twee /project/bin/twee-pg61l --wall-factor 15 \
  --args="--abstract-time 2000 --no-eqhint-consider --conditional-encoding fresh" > loops/RST3_CL.log 2>&1 &
CL=$!
echo "continuation $LOOP, climber $CL $(date '+%d %T')" >> loops/RST3.pids
wait $LOOP
echo "second part exit $? $(date '+%d %T'): $(wc -l < loops/RST3/solved.tsv) solved, $(wc -l < loops/RST3/r1/results.tsv) rows" >> loops/RST3.pids
T0=$(date +%s); until [ $(date +%s) -ge $((T0 + 120)) ]; do sleep 5; done
KIDS=$(ps -u $(id -u) -o pid=,ppid= | awk -v p=$CL '$2==p {print $1}' | tr '\n' ' ')
kill $CL 2>/dev/null; tail --pid=$CL -f /dev/null; [ -n "$KIDS" ] && kill $KIDS 2>/dev/null
echo "climber stopped $(date '+%d %T'): $(grep -c . loops/RST3_CL/climb.tsv 2>/dev/null) climb rows" >> loops/RST3.pids
