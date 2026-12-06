# exp99: fill lemmas of other originals with the same axioms (climb.py --true-class)

**Question.** A climber fill lemma (true_k: a gap of a sketch proof, proved from the original's axioms, with a premise
record in fillprem.tsv) is a theorem of every original with the same axiom lines (lemmas.axiom_key). Until now each
original saw only its own (climb.py --share: "their true lemmas stay theirs"). Do another original's fill lemmas let the
climber's finals prove goals that its own do not?

**Why now.** CLS71's listening proved nil3_26__goal_518 (9 times) and aK2_eq_aK3_l__goal_560 (6 times) in finals of
nil3_31 and nil3_24 goals, with those originals' fill lemmas (refused until loop.py 223e2e0, see
[notes](2026-12-05-reclimb-changed.md)); both goals' own finals had failed. Then a direct run of nil3_26 518 with all
112 of nil3_31's fill lemmas as axioms and no hints gave up at 300 s, so the lemmas alone are not enough: the test is
the climber's finals (hints, sketches, listening) with the class's lemmas added.

**Set.** sets/classfill99.re: the 119 goals unsolved in loops/UL/solved.tsv (sets/all, outside sets/cls71f.excl)
whose original has another original with the same axioms holding fill lemmas in loops/CLS71 (true.tsv, true_pool.tsv):
nsmr_to_aa1 56 (with nsmr_to_aK1's), ns_to_aa1_c 20 (ns_to_aa1_e's), aK2_eq_aK3_gen 6, nsmr_to_aK1 6, aK2_eq_aK3_l 3,
mbol_to_nil3 3, nil3_31 3, nil3_15to7 2, nil3_1K_e 2, nil3_24 2 and 16 originals with 1. Every one has had 640 s finals
before (rounds 1-3 of [the fill pool](2026-11-29-fill-pool.md)) and many a 2,560 s one, all without a proof.

**Method.** climb.py `--true-class K` (commit below): each run and fill check of target T also gets up to K fill lemmas
of the other originals with T's axiom key, those used in the most DIR/used.tsv rows at the climber's start first (a
listen:X row's true_k counted for X's original; ties: lower k), skipping a canonical key that T's own fill lemmas or an
earlier pick has. Label xtrue_<k>_<original>: that original's true_k in this dir. Records: used.tsv and fillprem.tsv
carry the xtrue names; exp/trust.py resolves xtrue_<k>_<o> to FILL:<dir>:<o>:true_<k> (and resolve() no longer takes
an unknown xtrue name as a problem axiom); loop.py listen_bad_premises allows xtrue names (both branches).

**Run.** abs/cls71u.sh (cls71t plus `--true-class "${TCLASS:-0}"`), the settings of round three at J=8:
`RECLIMB=sets/classfill99.re EXCLUDE=sets/cls71f.excl J=8 FINAL=640 MORE=1 CHANGED=0 TCLASS=40 bash abs/cls71u.sh`
(final-cpu 6400 by default, listening 300 + class 150): climb.py 1558663 from 6 Dec 06:58:03, log line 6347 and
climb.tsv row 57,771 on. The first 8 finals had 40 class lemmas each for nsmr_to_aa1/nsmr_to_aK1, 24 for ns_to_aa1_c,
8 for mbol_to_nil3 (after the key dedup).

At 07:03:02 restarted at J=12 (climb.py 1560555, log line 6354 on; the 8 finals were 5 minutes old): production's cascade had run out again (0 twee of its own), so CLS71's 8 were the only twee running.

**Readout.** Proofs of the 119 (finals and listened), and for each the xtrue names its used.tsv row has: a proof
using one is the class lemmas' credit. Baseline: round three, 640 s, 1 of 157 (no class lemmas). No placebo arm: the
set is small and the yield low; attribution is by the used names. Then trust.py on the new proofs (--exposed).

**Result.** 113 finals (113 goals; the run was stopped at 13:47:26 with 6 finals running, ns_to_aa1_c 416 and 419,
nsmr_to_aa1 896, 939 and 940, nil3_15to7 490, to resume the 2,560 s rung), **3 goals proved, all with class lemmas**:
1 by its final (aK2_eq_aK3_gen 697) and 2 by listening (nil3_26 518 and aK2_eq_aK3_l 560, the two goals whose
listened proofs had been refused before 223e2e0). Round three (640 s, no class lemmas, 157 finals): 1. Class lemmas in
the records: 125 used.tsv rows of 29 goals (122 sketch proofs, 2 listened, 1 final) and 11 new fill lemmas with xtrue
premises (nsmr_to_aa1 6, aK2_eq_aK3_1243b 5). All 3 goals are outside the exposed originals and not holdout. The
largest groups, nsmr_to_aa1 (56, with nsmr_to_aK1's lemmas) and ns_to_aa1_c (20), proved nothing.

Kept: the 2,560 s rung resumes with --true-class 40 (abs/cls71u.sh, sets/ladder2560u.re).

Details:

* aK2_eq_aK3_gen__goal_697 (not holdout), final 57 of the run, 229 s (climb.tsv: final THM, 1,926 hints, 16 own fill
  lemmas): its used.tsv row has 7 class lemmas, xtrue_0/3/6/9/14/16/20_nil3_1K_b (fill lemmas proved from climbs of
  nil3_1K_b 376, 403, 418 and 419, each with a fillprem record), beside true_0..58 of its own (16) and 173 lemma_*
  names. Its five earlier finals (246 to 1,316 s) had failed. Recorded in CLS71 and UL solved.tsv by 10:42:51.
  aK2_eq_aK3_gen is not an exposed original, so --exposed trust takes it on trust; a strict trust run (no --exposed)
  tests the xtrue resolution of its record.
  Then its 'direct' rerun (no fill lemmas, with the final's proof as hints) proved it in 94 s, and that row is its
  record (trust.py takes a goal's last used.tsv row): the class lemmas found the first proof, whose hints replay
  without them. The xtrue names in the records (94 used.tsv rows, 8 fillprem rows: nsmr_to_aa1 true_680/684/685,
  aK2_eq_aK3_1243b true_382..386) all name a fill lemma of this dir that has a premise record.
  A strict trust run (loops/TRUSTNOW/t1042strict, no --exposed, 10:42-12:08) leaves 697 untrusted like 7,249 other
  later proofs (7,250 untrusted against t0944strict's 7,173 of 51,305): its missing deps are 103 kNN lemma goals of
  other originals that the strict mode does not trust; no xtrue name occurs in its .untrusted, .missing or .roots.
* nil3_26__goal_518 (not holdout, not exposed), 13:45: listened in the 640 s final of nil3_31__goal_573 (final 112 of
  the run) and credited, rerun with its proof in 90 s: the first credit of the 6 Dec listen fix (loop.py 223e2e0).
  Its used.tsv row (tag listen:nil3_31__goal_573) has 13 of nil3_31's fill lemmas (true_N), 58 lemma_* names and 12
  class lemmas: xtrue_14/41/45_nil3_25, xtrue_20_nil3_29, xtrue_22/34_nil3_30, xtrue_5/6/7/23/29_nil3_24,
  xtrue_6_aK2_eq_aK3_l. It had been proved 9 times by listening and refused before (nil3_31 573's 2,560 s final at
  04:38-06:30 proved nothing).
* aK2_eq_aK3_l__goal_560, listened in the 640 s final of nil3_31__goal_555 and credited (rerun 363 s): 9 of nil3_31's
  fill lemmas, 62 lemma_* names and 14 class lemmas (nil3_24, nil3_25, nil3_27, nil3_29, nil3_30). Proved 6 times by
  listening and refused before.
* Fix (climb.py 7d1a59f, next restart): a proof's fill-lemma total counted only true_*, so a proof using only xtrue
  lemmas would have skipped the 'direct' rerun and been called direct.
