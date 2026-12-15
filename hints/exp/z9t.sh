#!/bin/bash
# Z9T (14 Dec; notes/2026-12-14-z9-tail.md): Z9 (the system from zero on all 51,784 goals, 8 hours, 44,161) continued for
# HOURS more (default 40) on a reflink copy (loops/Z9T, Z9T.xfer, Z9T_GML, Z9T_GF; loops/Z9 stays the 8-hour record), with
# its saved loop.py, transfer and derived-rule commands (as abs/z9cont.sh: no --init, --cascade-continue, --cascade-hours)
# and the climber beside it from the start (climb.py --live loops/Z9T in loops/Z9T_CL: production's settings, abs/cls71y.sh,
# without anything that reads production's or CLS71's state; -j CJ (4), --cpus 20, FINAL (160) abstract s finals, the CPU
# cap FINAL_CPU (1600)). loops/Z9T.curve: every 10 minutes epoch, solved goals, the climber's real proofs.
cd /project/hintwork
for d in Z9T Z9T.xfer Z9T_GML Z9T_GF Z9T_CL; do [ -e loops/$d ] && { echo "loops/$d exists"; exit 1; }; done
if ps -u $(id -u) -o args= | awk '$0 ~ /loops\/Z9[ .,_]/ || $0 ~ /--dst Z9[ ]/' | grep -q .; then echo "a Z9 process runs"; exit 1; fi
cp -a --reflink=auto loops/Z9 loops/Z9T; cp -a --reflink=auto loops/Z9.xfer loops/Z9T.xfer
cp -a --reflink=auto loops/Z9_GML loops/Z9T_GML; cp -a --reflink=auto loops/Z9_GF loops/Z9T_GF
for d in Z9T.xfer Z9T_GML; do rm loops/$d/hints; ln -s /project/hintwork/loops/Z9T/hints loops/$d/hints; done
echo "copied $(date '+%d %T'): $(cut -f1 loops/Z9T/solved.tsv | sort -u | wc -l) solved, $(wc -l < loops/Z9T/r1/results.tsv) rows" >> loops/Z9T.pids
fix() {   # Z9's paths in one saved argument -> Z9T's
  case "$1" in
    loops/Z9) echo loops/Z9T ;; loops/Z9.xfer) echo loops/Z9T.xfer ;; Z9) echo Z9T ;; Z9_GF) echo Z9T_GF ;;
    Z9,Z9.xfer) echo Z9T,Z9T.xfer ;; /project/hintwork/loops/Z9_GF) echo /project/hintwork/loops/Z9T_GF ;;
    /project/hintwork/loops/Z9_GML) echo /project/hintwork/loops/Z9T_GML ;; *) echo "$1" ;;
  esac
}
rd() { local -n o=$2; o=(); local skip=0 x; while IFS= read -r x; do [ $skip = 1 ] && { skip=0; continue; }; [ "$x" = --init ] && { skip=1; continue; }; o+=("$(fix "$x")"); done < "$1"; }
rd loops/Z9.cmd.2737443 C; rd loops/Z9.cmd.2737562 X; rd loops/Z9.cmd.2737566 G
printf '%s\n' "${C[@]}" > loops/Z9T.cmd.loop; printf '%s\n' "${X[@]}" > loops/Z9T.cmd.xfer; printf '%s\n' "${G[@]}" > loops/Z9T.cmd.gml
grep -n "Z9\b\|Z9[._,]" loops/Z9T.cmd.loop loops/Z9T.cmd.xfer loops/Z9T.cmd.gml | grep -v Z9T && { echo "a Z9 path left"; exit 1; }
export TWEE_PG_ARGS="--pg-threshold 0.25 --ground-joining-branch-limit 100"
"${C[@]}" --cascade-continue --cascade-hours "${HOURS:-40}" > loops/Z9T.log 2>&1 &
LOOP=$!
until [ loops/Z9T/config.json -nt loops/Z9/config.json ] && [ "$(stat -c %Y loops/Z9T/config.json)" -ge "$(stat -c %Y loops/Z9T.pids)" ] || ! kill -0 $LOOP 2>/dev/null; do sleep 2; done
"${X[@]}" > loops/Z9T.xfer.log 2>&1 &
XF=$!
"${G[@]}" > loops/Z9T.gml.log 2>&1 &
GM=$!
mkdir -p loops/Z9T_CL
GHCRTS=-M12g TWEE_PG_ARGS="--pg-threshold 0.25 --ground-joining-branch-limit 100" TWEE_LEMMA_EQN=1 \
python3 /project/twee/hints/climb.py sets/all loops/Z9T_CL --live loops/Z9T \
  --true-class 40 --true-class-subset --final-cpu "${FINAL_CPU:-1600}" --final-only-ab --final-hints-ab --true-pool 2000 --true-ab \
  --refill --refill-failed 30 --listen 300 --listen-dist 100000 --listen-class 150 \
  --m 8 --knn 8 --theories 4 --theory-explore 2 --theory-lemmas 10 --updown --up-single --weaken 4 --chain --fill 3 \
  --min-sketch-steps 30 --runs 20 --sketch-time 5 --final-time "${FINAL:-160}" -j "${CJ:-4}" --cpus "${CPUS:-20}" -- \
  --model --model-fixed /project/hintwork/models/rm4t.bin,/project/hintwork/models/rm4t.vocab --model-theory \
  --lemmas 30 --lemma-knn 400 --lemma-subsets --lemma-after --pool original --twee /project/bin/twee-pg61l --wall-factor 15 \
  --args="--abstract-time 2000 --no-eqhint-consider --conditional-encoding fresh" > loops/Z9T_CL.log 2>&1 &
CL=$!
echo "started $(date '+%d %T'): loop $LOOP, transfer $XF, derived-rule $GM, climber $CL" >> loops/Z9T.pids
while kill -0 $LOOP 2>/dev/null; do
  printf '%s\t%s\t%s\n' "$(date +%s)" "$(cut -f1 loops/Z9T/solved.tsv | sort -u | wc -l)" \
    "$(awk -F'\t' '$4=="THM" && ($2=="final" || $2=="direct" || $2=="chain")' loops/Z9T_CL/climb.tsv 2>/dev/null | cut -f1 | sort -u | wc -l)" >> loops/Z9T.curve
  T0=$(date +%s); while kill -0 $LOOP 2>/dev/null && [ $(date +%s) -lt $((T0 + 600)) ]; do sleep 10; done
done
echo "loop ended $(date '+%d %T'): $(cut -f1 loops/Z9T/solved.tsv | sort -u | wc -l) solved" >> loops/Z9T.pids
desc() { for k in $(ps -o pid= --ppid $1); do desc $k; done; echo $1; }
for p in $CL $XF $GM; do kill $(desc $p) 2>/dev/null; done
echo "side loops stopped $(date '+%d %T')" >> loops/Z9T.pids
