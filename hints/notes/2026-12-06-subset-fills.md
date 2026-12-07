# exp101: fill lemmas of originals with a subset of the target's axioms (climb.py --true-class-subset)

**Question.** exp99 ([class fills](2026-12-06-class-fills.md)) shared fill lemmas between originals with the same
axioms (3 of 113 proved, all with them); exp100 ([120](2026-12-06-class-fills-120.md)) added nothing with more of
them. A fill lemma is a theorem of its original's axioms (and of lemmas from theories within them), so it is also a
theorem of every original whose axioms include those. Does that reach the goals with no same-axiom original, nslm_to_aa1's
163 above all?

**Soundness.** The problems keep a conditional goal's hypotheses inside the conjecture formula (no hypothesis or
'goals' axioms in the 4,000 problem files checked), and fill checks leave the conjecture line out, so a fill lemma
rests on its original's axioms and lemmas only. The subset test compares axiom formulas ('cnf:'/'fof:' plus the formula
without spaces, names dropped) of each original's first goal (all goals of an original have the same axioms). The
--exposed trust rule (every lemma comes from theories within the target's) still holds.

**Set.** By that test 329 of the unsolved goals (loops/UL/solved.tsv at 23:00, sets/all, outside sets/cls71f.excl)
have an original with a proper subset of their axioms holding CLS71 fill lemmas: sets/subsetfill101.re. First
(sets/subsetfirst101.re): the 218 of them whose original has no same-axiom original with fill lemmas, so no class
lemmas before: nslm_to_aa1 163 (19 axioms; the 13 originals of 17 axioms, Ka1_eq_Ka2, Ka_eq_aK3, aK2_eq_aK3_1243b, ...,
with 1,541 fill lemmas are a subset), aK2_eq_aK3_m 23, ns_to_aa1_b 7, lra2aa 6, aK2_eq_aK3_a 5, aK2_eq_aK3_b 3, ...
R1dist_to_aa1 (57) has none.

**Method.** climb.py `--true-class-subset` (7dae472): class_true's candidates also come from originals whose axiom
formulas are a proper subset of the target's; the rest as --true-class (most used first, K=40, labels
xtrue_<k>_<original>, trust.py resolution unchanged).

**Run.** abs/cls71v.sh (cls71u plus `${TSUB:+--true-class-subset}`): `FIRST=sets/subsetfirst101.re
RECLIMB=sets/subsetfill101.re EXCLUDE=sets/cls71f.excl J=12 FINAL=640 MORE=1 CHANGED=0 TCLASS=40 TSUB=1 bash
abs/cls71v.sh`: climb.py 1656549 from 6 Dec 23:04:58, log line 6563 and climb.tsv row 59,631 on (the rung's 8 finals
from 22:52 stopped, none done). The first 12 finals (nslm_to_aa1 1311-1454) carry 40 class lemmas each, from
aK2_eq_aK3_1243b (23-27), Ka_eq_aK3 (9-10), aK1_eq_aK3 (2-3) and others. 329 finals at about 35 min and J=12: about
16 hours.

**Readout.** Proofs (finals and listened) and their xtrue names by source original (subset or same axioms); the
baseline for these goals is their earlier finals: all unsolved after 640 s finals in rounds 1-3 and many after
2,560 s ones (the rung: 1 of 76).

**Result (stopped 7 Dec 05:33 after 108 finals; climb.tsv rows 59,631-60,857).** 0 proved: 108 finals, all NO (108 of them on the first list), and no listened proof. Finals by original: nslm_to_aa1 72, aK2_eq_aK3_m 16, lra2aa 5, aK2_eq_aK3_a 4, aK2_eq_aK3_b 2, ns_to_aa1_b 2, aK2_eq_aK3_i 1, im2_24_to_25 1, aK2_eq_aK3_s 1, aK2_eq_aK3_d 1, nil3_1K 1, nil3_1K_f 1, lraa2a 1. One of them (nslm_to_aa1 1311) was killed by memwatch at 7 GB. The sketch runs proved 191 of 968 sketch goals; 119 sketch proofs of 36 first-list goals used class lemmas (aK2_eq_aK3_1243b 242, Ka_eq_aK3 74, aK1_eq_aK3 12, aK2rev 8, aKperms_1 3 name uses), and a few new fill lemmas rest on them, but no final closed. So the subset lemmas are used in the climb, but do not reach the goals at 640 s; most of these goals (nslm_to_aa1: 190 solved goals above its first unsolved one, 1079) are isolated hard steps between solved neighbours, not a frontier. Stopped at about a third of the list; the 2,560 s rung resumed with the subset lemmas on (climb.py 1695503, TSUB=1), so these goals get them with the longer search there.

**Later (7 Dec 15:00).** In the 2,560 s rung with the option on, nslm_to_aa1 1395 proved by its final with 33 subset class lemmas among its 72 fill lemmas (aK2_eq_aK3_1243b 22, Ka_eq_aK3 7, ...); the direct rerun without fill lemmas failed, so it is a chain proof resting on them, credited 16:30, trusted (loops/TRUSTNOW/t1631, 0 untrusted). Details in [the rung's note](2026-12-05-reclimb-changed.md).
