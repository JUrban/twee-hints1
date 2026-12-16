#!/bin/bash
# (16 Dec) cls71aa: cls71z plus ${FALL:+--final-args "$FALL"} (climb.py 1b718c2: extra twee args for every final and direct
# run) and ${ROUNDS:+--reclimb-rounds} (climb.py d951ae6: when no list goal is left to start, RECLIMB and FIRST are read
# again and a new round starts, --reclimb-more counting from it: the next list goes into the same file, no restart).
# exp115's arm for all: FALL="--cp-renormalise-threshold 1000" (never renormalise; notes/2026-12-15-queue-renorm-long.md:
# 1.23-1.46x the search at equal CPU, 606's proof in 0.74x the CPU, production's deep runs 1.07 against 0.89 proofs per CPU h).
# Launch: FALL="--cp-renormalise-threshold 1000" ROUNDS=1 XFER=sets/xfer109.map TPOOL=4000 FIRST=... RECLIMB=... EXCLUDE=sets/cls71f.excl J=8 FINAL=2560 FINAL_CPU=5200 MORE=1 CHANGED=0 TCLASS=40 TSUB=1 HEAP=12g bash abs/cls71aa.sh
# (15 Dec, exp115) cls71z: cls71y plus ${FARGS:+--final-args-ab "$FARGS"} (climb.py b02c1d2): the targets with crc32("args:"+t) odd
# get FARGS in their final and direct runs. exp113/114 (notes/2026-12-15-queue-renorm-long.md): renormalising the queue costs a
# 2,400 s final 17% of its CPU and a quarter less search; FARGS="--cp-renormalise-threshold 1000" (never renormalise, exp26's B arm
# in production's deep runs) gave 1.23-1.46x the considered pairs at equal CPU and the same peak memory.
# Launch: FARGS="--cp-renormalise-threshold 1000" XFER=... TPOOL=4000 FIRST=... RECLIMB=... EXCLUDE=sets/cls71f.excl J=8 FINAL=2560 FINAL_CPU=5200 MORE=1 CHANGED=0 TCLASS=40 TSUB=1 HEAP=12g bash abs/cls71z.sh
# (13 Dec, exp105c) cls71y: cls71x with --true-pool "${TPOOL:-2000}": nslm_to_aa1's re-proved lemmas (917 rows) take its
# pool to 2,027 labels, past the 2,000 at which climb.py keeps no new fill lemma of the original (TPOOL=4000 leaves room).
# Launch: XFER=sets/xfer105.map TPOOL=4000 RECLIMB=... FIRST=... EXCLUDE=sets/cls71f.excl J=5 FINAL=2560 FINAL_CPU=7200 MORE=1 CHANGED=0 TCLASS=40 TSUB=1 HEAP=12g bash abs/cls71y.sh
# (13 Dec, exp105b) cls71x: cls71w plus ${XFER:+--xfer "$XFER"} (climb.py: each target listed in XFER also gets its
# re-proved lemmas from originals with more axioms, pool rows exp/xferpool.py installed in DIR/true_pool.tsv;
# notes/2026-12-12-xfer-stronger.md).
# Launch: XFER=... RECLIMB=... EXCLUDE=sets/cls71f.excl J=5 FINAL=2560 FINAL_CPU=7200 MORE=1 CHANGED=0 TCLASS=40 TSUB=1 HEAP=12g bash abs/cls71x.sh
# (11 Dec, exp103) cls71w: cls71v plus GHCRTS=-M${HEAP:-12g}: twee is built with -with-rtsopts=-M6g, and the first 10,240 s
# finals ended at 5,543 s and 6,091 s (nslm_to_aa1 1408, nsmr_to_aa1 881) where their 2,560 s finals had run to the 7,200 s CPU
# cap: a copying GC needs about twice the live heap. GHCRTS overrides the built-in limit (checked: -M60m gives
# "Heap exhausted", rc 251). memwatch goes to 13 GB per run (45 GB in all) with it.
# Launch: FIRST=... RECLIMB=sets/rung10k103.re EXCLUDE=sets/cls71f.excl J=4 FINAL=10240 FINAL_CPU=28800 MORE=1 CHANGED=0 TCLASS=40 TSUB=1 HEAP=12g bash abs/cls71w.sh
export GHCRTS="-M${HEAP:-12g}"
# (6 Dec, exp101) cls71v: cls71u plus ${TSUB:+--true-class-subset} (climb.py: class lemmas also from originals whose axiom
# formulas are a proper subset of the target's).
# Launch: FIRST=sets/subsetfirst101.re RECLIMB=sets/subsetfill101.re EXCLUDE=sets/cls71f.excl J=12 FINAL=640 MORE=1 CHANGED=0 TCLASS=40 TSUB=1 bash abs/cls71v.sh
# (6 Dec, exp99) cls71u: cls71t plus --true-class "${TCLASS:-0}" ${TSUB:+--true-class-subset} (climb.py: each run also gets up to TCLASS fill lemmas of the
# other originals with the same axioms, labels xtrue_<k>_<original>).
# Launch: RECLIMB=sets/classfill99.re EXCLUDE=sets/cls71f.excl J=8 FINAL=640 MORE=1 CHANGED=0 TCLASS=40 bash abs/cls71u.sh
# (6 Dec) cls71t: cls71s plus ${FIRST:+--reclimb-first "$FIRST"}: the goals named in FIRST first (the finals whose listening
# proved nil3_26__goal_518 and aK2_eq_aK3_l__goal_560 with their fill lemmas, credited since loop.py 223e2e0).
# Launch: FIRST=sets/listenfirst.re RECLIMB=sets/ladder2560r.re EXCLUDE=sets/cls71f.excl J=8 FINAL=2560 FINAL_CPU=7200 MORE=1 CHANGED=0 bash abs/cls71t.sh.
# (5 Dec) cls71s: cls71r plus --reclimb-changed "${CHANGED:-30}" ${FIRST:+--reclimb-first "$FIRST"} (climb.py cc55517) and --reclimb-more "${MORE:-0}": a goal of the
# list gets another final whenever its 30 nearest proven siblings (its lemma axioms) changed since its last final, with
# no per-run limit; third 640 s pool finals in unchanged contexts had proved 1 of 157. notes/2026-11-29-fill-pool.md.
# Launch: RECLIMB=sets/ladder640g.re EXCLUDE=sets/cls71f.excl J=10 bash abs/cls71s.sh.
# (29 Nov) cls71r: cls71q plus --refill-failed 30 (exp97b, notes/2026-11-29-fill-pool.md): every gap never proved, of
# originals with unsolved goals, re-tried once at 30 s with its last target's context, 2 workers beside the climbs.
# Launch: RECLIMB=sets/ladder640b.re EXCLUDE=sets/cls71f.excl J=4 bash abs/cls71r.sh.
# (29 Nov) cls71q: cls71p plus the fill-lemma pool (exp97, notes/2026-11-29-fill-pool.md): --true-pool 2000 (every proved
# fill lemma kept, past the 60 cap, in true_pool.tsv), --true-ab (crc32("true:"+target) odd: the 60 from climbs of the
# nearest goals; even: the first 60, as before) and --refill (the start re-proves the fills dropped by the cap).
# Launch: RECLIMB=sets/ladder640b.re EXCLUDE=sets/cls71f.excl J=4 bash abs/cls71q.sh.
# (29 Nov) cls71p: the time ladder's 640 abstract s rung for the 313 unsolved goals in neither climber's list (sets/ladder640b.re:
# two 160 s CLS71 finals and a 40 s quick CLQ83 final each, never a 640 s one), after CLS71's 2,560 s list ran out (125 of
# its 185 goals solved): cls71o.sh with one more final each (--reclimb-more 1, --reclimb-max 99), 640 s finals, the CPU cap
# 6,400 s (FINAL_CPU). Launch: RECLIMB=sets/ladder640b.re EXCLUDE=sets/cls71f.excl J=4 bash abs/cls71p.sh.
# (27 Nov) cls71o: cls71n plus --final-cpu "${FINAL_CPU:-7200}" (climb.py): the 2,560 s rung's finals capped at 7,200 s CPU
# in place of 10 x (25,600 s): its 24 finals from climb.tsv row 45,275 proved 6, all within 3,692 s; the 10 past 7,200 s
# proved none (15.3 of the 50.1 h past 7,200 s). abs/cls71reap.sh applied the cap to the running cls71n from 27 Nov.
# Launch as cls71n: RECLIMB=sets/ladder2560.re EXCLUDE=sets/cls71f.excl J=4 bash abs/cls71o.sh.
# (27 Nov 01:20) cls71n: the ladder's 2,560 s rung (exp95): cls71m with 2560 s finals, -j 2 (memory: 640 s runs held 2-4 GB),
# --reclimb-max 4, on sets/ladder2560.re: the 185 unsolved goals with a failed 640 s final (CLQ83 since climb.tsv row
# 2093, 148; CLS71's third finals from row 44,987, 37). cls71m's third 640 s finals: 0 of 37; exp85e: continuing the
# default longer beats restarts. Launch: RECLIMB=sets/ladder2560.re EXCLUDE=sets/cls71f.excl bash abs/cls71n.sh.
# (26 Nov 19:20) cls71m: cls71l as the ladder's next rung: 640 s finals (FINAL 640) on its own list only (--list-only,
# climb.py; not production's new stalled goals, which CLQ83 takes at 640 s), a third final each (--reclimb-max 3): at
# 19:18 all 1,222 unsolved goals of sets/cls71all.re outside sets/cls71f.excl had two failed CLS71 finals (160 s) and
# CLS71 ran no twee. -j 5 (640 s runs grow to 2-4 GB). Launch: RECLIMB=sets/cls71all.re
# EXCLUDE=sets/cls71f.excl,sets/ladder640.re bash abs/cls71m.sh (ladder640.re is CLQ83's list).
# (26 Nov 15:09) cls71l: cls71k plus TWEE_LEMMA_EQN=1:
# a conditional goal whose hypothesis has a variable side runs as its equivalent equation (TWEE_LEMMA_EQN=1,
# lemmas.equation_problem in lemma_problem; lemmas 6234ec7). exp94 (the 134 unsolved such goals, plainlive's settings):
# 60 s equation 2 proved, the original 0, original only 0; 5 s 1 against 0.
# Launch: RECLIMB=sets/cls71all.re EXCLUDE=sets/cls71f.excl bash abs/cls71l.sh.
# (26 Nov 02:19) cls71k: cls71j plus --listen-class "${LCLASS:-150}" (climb.py 0edb5ad, as production's ul88): each
# final also listens to up to 150 unsolved plain goals of the other originals with the same axioms; lp.listen_credit
# checks such a proof's premises and names its lemma_goal_N for trust.py. ul88's first 1.5 h: 28 listened credits,
# 15 of them across originals. Launch: RECLIMB=sets/cls71all.re EXCLUDE=sets/cls71f.excl bash abs/cls71k.sh.
# (25 Nov 22:03) cls71j: cls71i.sh with --listen 300 --listen-dist 100000: each final listens to all its original's unsolved plain
# goals (up to 300), not the nearest 8 within 10; with twee-e61m the search is unchanged and 120 listened goals cost
# +4.6% CPU in a 160 s final (exp90, notes/2026-11-25-time-ladder.md).
# (25 Nov) cls71i: cls71h.sh plus --listen 8 and --twee /project/bin/twee-pg61l (twee-e61l): each final carries up to 8 of
# its original's unsolved plain-equation goals within 10 as listened goals; one proved is rerun with its proof printed
# and recorded as a real proof (exp89: 2 of 117 at 320,000 pairs; notes/2026-11-25-time-ladder.md, "exp89").
# (25 Nov) cls71h: cls71g.sh with --final-hints-ab in place of --final-nopool-ab: three arms of the finals by (crc32 >> 3) % 3,
# the pool hints, the sketch hints only, the sketch hints and the 10 nearest solved siblings' proof steps (exp88b:
# 11, 10 and 12 of 22 stalled goals at 160,000 pairs, 16 together).
# (25 Nov) cls71g: cls71f.sh plus --share loops/CLQ83 (SHARE): the 640 s rung's sketch and fill hints too (as clq87c.sh
# shares CLS71's; notes/2026-11-25-time-ladder.md, "hint sharing").
# (25 Nov) cls71f: cls71e.sh plus --final-nopool-ab: the finals of targets with bit 3 of crc32 set get the sketch hints only,
# no pool hints (without production's hints 22 stalled goals at 160,000 pairs: 10 proofs against 11, 14 together, fewer
# pairs on 6 of the 7 both proved; notes/2026-11-25-time-ladder.md, exp88).
# (24 Nov) cls71e: cls71d.sh with -j 10 (J): exp82c ended at 12:59, and the climber, at 2.2-3.5 proofs per CPU h the best
# producer, used all 8 threads; the cap (a climb starts only while fewer than 20 other twee processes run) still holds.
# (24 Nov) cls71d: cls71c.sh plus (1) --final-only-ab: targets with bit 2 of crc32 set get only the 160 s final, the others
# the full climb, to measure what a climb adds to its final (notes/2026-11-23-climber-restart.md, "final-only A/B");
# (2) twee --conditional-encoding fresh: Horn assumptions cost 8x the CPU with the default encoding (exp82), no change
# without them; (3) -j 8 (J): HLW1 ended at 08:48, and the cap (fewer than 20 other twee processes) still holds.
export TWEE_PG_ARGS="--pg-threshold 0.25 --ground-joining-branch-limit 100"
export TWEE_LEMMA_EQN=1
cd /project/hintwork
mkdir -p loops/CLS71
python3 /project/twee/hints/climb.py sets/all loops/CLS71 --live loops/UL ${XFER:+--xfer "$XFER"} ${FALL:+--final-args "$FALL"} ${FARGS:+--final-args-ab "$FARGS"} ${ROUNDS:+--reclimb-rounds} --exclude "${EXCLUDE:-sets/localheads71}" --reclimb "${RECLIMB:-sets/ladder640b.re}" --reclimb-max 99 --reclimb-more "${MORE:-0}" --reclimb-changed "${CHANGED:-30}" ${FIRST:+--reclimb-first "$FIRST"} --list-only --true-class "${TCLASS:-0}" ${TSUB:+--true-class-subset} --final-cpu "${FINAL_CPU:-6400}" --final-only-ab --final-hints-ab --true-pool "${TPOOL:-2000}" --true-ab --refill --refill-failed 30 --listen "${LISTEN:-300}" --listen-dist "${LDIST:-100000}" --listen-class "${LCLASS:-150}" --share "${SHARE:-/project/hintwork/loops/CLQ83}" \
  --m 8 --knn 8 --theories 4 --theory-explore 2 --theory-lemmas 10 --updown --up-single --weaken 4 --chain --fill 3 \
  --min-sketch-steps 30 --runs 20 --sketch-time 5 --final-time "${FINAL:-640}" -j "${J:-2}" --cpus "${CPUS:-20}" -- \
  --model --model-fixed /project/hintwork/models/rm4t.bin,/project/hintwork/models/rm4t.vocab --model-theory \
  --lemmas 30 --lemma-knn 400 --lemma-subsets --lemma-after --pool original --twee /project/bin/twee-pg61l --wall-factor 15 \
  --args="--abstract-time 2000 --no-eqhint-consider --conditional-encoding fresh" >> loops/CLS71.log 2>&1
echo "CLS71 ended $(date '+%d %T')" >> loops/CLS71.log
