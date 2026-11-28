# exp96: the assumption trigger (28 Nov)

**Question (the user, 28 Nov, after "are the climbers successful in proving the missing goals in stronger
theories?": "yes, add the trigger").** A climber's sketch run proves a stalled target T with assumptions. When
every assumption is a goal and those goals get proved, the sketch is a proof of T from proved goals. Rerun T at once
with exactly those goals as lemmas, instead of waiting for production to reach it.

**What the analysis before it showed** (loops/CLS71 and loops/CLQ83, used.tsv and climb.tsv, 28 Nov evening):
CLS71's sketches proved the target with assumptions in 1,094 of 4,397 climbs with a final, 788 of them with a single
assumption at the smallest set; of CLS71's 1,402 one-assumption target proofs 917 assumed a kNN goal of another
original and 153 a sibling goal. Every target whose single assumed goal is proved now is proved itself (CLS71 342 of
342, CLQ83 48 of 48); by solved.tsv order the assumption came first in 146 of CLS71's pairs (the target a median 26
records later) and the target first in 196. So production already reaches these targets; the trigger makes it
immediate, and it fires on the targets still waiting.

**How it works.**
* exp/assumetrig.py CTX OUT: the used.tsv rows (5-column format, from 24 Nov) of sketch runs (tag sN or rNsN,
  weakened flag 0) of targets not in CTX; each used label resolved to a goal: assume_* through column 4's
  label=source (assume_goal_J: the original's goal J), lemma_goal_J, lemma_knn_I_<goal>. Left out: a true_ label
  (a climber's fill lemma, not a goal), an assumption with no source goal (assume_thy_*, assume_law_*, assume_gen_*),
  a lemma label without a goal, another original's goal whose axioms are not a subset of T's. A row whose goals are
  all in CTX is ready; the union over T's ready rows is T's lemma list, the rows' DIR/sketches/T/<tag> its hint files.
  OUT.only, OUT.lemmas, OUT.hmap; OUT.waiting: targets whose sketches wait on unproved goals (fewest missing);
  tried.tsv: a target runs again only when its lemma set changes.
* exp/condprove.py --lemmas-file F --hints-map F (new): the listed goals as lemma axioms (own original lemma_goal_J,
  others lemma_knn_<900+i>_<goal>, which condimport.py and trust.py resolve as any kNN lemma), the hint files as the
  goal's --hints-file OUT/h/<goal>.hints (condimport.py reruns with it).
* abs/assumetrig.sh (exp/prod/side/assumetrig.sh): every 300 s, the context loops/UL/solved.tsv at the cycle's start
  (as plainlive8), assumetrig.py, then for a cycle with targets: condprove.py --sibs 0 --knn 0 --time 60 --proved
  -j 2, condimport.py into loops/ATR, merge.py loops/UL loops/ATR under cond/merge.lock. Log cond/ATR/log.

**Replay test** (results written 28 Nov 19:53:36): CTX = loops/UL/solved.tsv's 51,207 goals; the 650 solved targets with a 5-column
sketch row; assumetrig.py --targets (those 650 treated as unsolved): 115 ready. The 40 first by crc32 of the
target's line (exp/sets/atr96_test40.only, .lemmas: median 2 lemmas, at most 18), context without them (51,167
goals). condprove.py at 60 abstract s, -j 3: with the sketch hints 40 of 40 THM (3 s in all), without them 40 of 40
(6 s). condimport.py into a scratch dir: 40 of 40, no skips (kNN lemmas lemma_knn_900_... resolved). The trigger's
runs are tiny: the premises are exactly what the sketch proof used.

**Live** (abs/assumetrig.sh, PID 550386, from 28 Nov 19:54:52): first cycle: 280 sketch proofs of unsolved targets, 0 ready,
23 targets waiting on 21 unproved goals (cond/ATR/next.waiting); left out 139 rows with an assumption with no source
goal, 54 with a fill lemma.

**What it does not do.** Sketches through a theory conjecture or a fill lemma (true_) are not used: a fill lemma has
a real proof (DIR/fillhints, true.tsv) but no goal name trust.py could resolve. The 21 goals the waiting targets need
are a list worth proving first (each unlocks a target at once); nothing feeds them to production yet.
