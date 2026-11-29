#!/bin/bash
# exp97b (29 Nov): do gap fills that failed at 3 s prove with more time? climb.py --refill (non-live, no targets) on
# DIR/fillattempts.tsv, a sample of 400 never-proved nslm_to_aa1 gaps of loops/CLS71 marked proved=1 so --refill takes
# them, each with its last target's context today; DIR holds copies of CLS71's true.tsv and true_pool.tsv and
# loops/UL's solved goals. Usage: exp/fillprobe.sh DIR FILL_SECONDS (3: today's context alone; 30: plus time).
export TWEE_PG_ARGS="--pg-threshold 0.25 --ground-joining-branch-limit 100"
export TWEE_LEMMA_EQN=1
D=$1; F=$2
cd /project/hintwork
: > $D.empty
python3 -u /project/twee/hints/climb.py sets/all $D --targets $D.empty --true-pool 2000 --true-ab --refill \
  --fill $F --fill-max 40 -j 4 -- \
  --model --model-fixed /project/hintwork/models/rm4t.bin,/project/hintwork/models/rm4t.vocab --model-theory \
  --lemmas 30 --lemma-knn 400 --lemma-subsets --lemma-after --pool original --twee /project/bin/twee-pg61l --wall-factor 15 \
  --args="--abstract-time 2000 --no-eqhint-consider --conditional-encoding fresh"
echo "exit $?"
