# exp105: lemmas from originals with more axioms, checked by re-proof (12 Dec)

**Question.** The subset lemmas (exp101) give a target original T the proved goals of originals whose axioms are a
subset of T's. R1dist_to_aa1 (61 unsolved goals) has no such original. But a goal statement is a universally
quantified equation (no Skolem constants), so a goal G proved in an original O with *more* axioms is a theorem of T
whenever G's proof avoids O's extra axioms. Which axioms a proof used is not recorded (every axiom is named sos), so
G is re-proved under T's axioms instead, guided by its own proof steps (loops/UL/hints/G): a proof found is a proof
in T (checked: a printed re-proof cites only T's sos axioms and twee's goal-flattening definitions; hints are not
axioms). Do such lemmas help T's unsolved goals?

**Pool sizes** (12 Dec; candidates: solved goals of originals O with at most 2 axioms outside Ax(T), statements
neither a proved goal of T nor of a subset original): R1dist_to_aa1 11,043 (3,177 from 1-extra-axiom originals),
nslm_to_aa1 11,587 (8,465), nsmr_to_aa1 11,666 (8,558).

**Pilot** (exp/xfer105.py pilot R1dist_to_aa1 1 200 OUT --time 5 -j 8; seed 105; twee-e61v, 5 abstract s,
--max-term-vars 16, the goal's own proof steps as hints): 104 of 200 re-proved under R1dist_to_aa1's axioms, 55 s wall
on 8 cores.

**Run** (12 Dec 18:25:33): all 11,043 candidates of R1dist_to_aa1 with at most 2 extra axioms:
`python3 -I exp/xfer105.py pilot R1dist_to_aa1 2 100000 ~/.config/fc1dev/scratch/xfer105/R1dist_k2_all --time 5 -j 8`
(run from /project/hintwork). Next: an A/B on R1dist_to_aa1's unsolved goals with exp/condprove.py, A = the usual
kNN lemmas, B = A plus the validated lemmas nearest each goal (--lemmas-file) and their proof steps (--hints-map).

**Results.**

**Validation (12 Dec, ended 19:37:49).** All candidates with at most 2 extra axioms: 3149 of 11043 re-proved under
R1dist_to_aa1's axioms at 5 s (1 extra axiom: 1197 of 2417; 2 extra: 1952 of 8626). OUT ~/.config/fc1dev/scratch/xfer105/R1dist_k2_all.

**A/B on the 61 unsolved goals (A ended 18:54:44, B 20:13:09, C 20:14:35): A 0 of 61, B 0 of 61, C 0 of 61.** exp/condprove.py --proved
--trusted loops/TRUSTNOW/t0134.trusted --knn 30 --sibs 10 --time 60 -j 4 --twee /project/bin/twee-e61v --args "--max-term-vars 16
--ground-joining-branch-limit 100 --conditional-encoding fresh"; B adds the 30 re-proved lemmas nearest each goal
(xfer105.py lemmas, Jaccard of goal features; 27 in the first problem after condprove's dedup) with --lemmas-file --lemmas-xfer
(condprove.py's new option); C adds their proof steps as hints (--hints-map). Nothing at 60 s, but these goals have failed
2,560 s climber finals with class lemmas, so a 60 s test is not sensitive. **Replay (started 20:19:57):** the same arms A and B
on the 60 highest-numbered solved R1dist_to_aa1 goals (569-680; the goal itself is never a lemma: LemmaIndex skips it and the
pool holds no statement of R1dist_to_aa1's proved goals), condprove --all: do the lemmas prove more of them, or with fewer
critical pairs? (xfer105.py lemmas ... --goals FILE)

**Replay result (ended 20:35:54): A 35 of 60, B 36 of 60;** both 35, only A 0, only B 1: R1dist_to_aa1__goal_597 (A NO at 84.82 s, B 24.08 s) . B's proof of it uses
the re-proved lemmas aa3_15__goal_210 nil3_1K_e__goal_319 (printed proof, rpB/proofs/). On the 35 both proved, A was faster on 25 and B on 10 (seconds
column; B's problems are larger). A weak positive: a portfolio member for the goals of originals with no subset or class lemmas,
not a lever by itself. Next: whether the climber's 2,560 s finals for R1dist_to_aa1 should carry them (code in climb.py), weighed
against exp106's first results. The nslm_to_aa1 and nsmr_to_aa1 validations continue (4 cores) for the pool sizes.

**Pools for nslm_to_aa1 and nsmr_to_aa1** (xfer105.py pilot T 2 100000 OUT --time 5 -j 4, the climber's freed cores, paused
22:52-23:52 for memory): nslm_to_aa1: 2210 of 11587 (1 extra axiom: 1496 of 7894; ended 12 Dec 22:25:00); nsmr_to_aa1: 2293 of 11667 (1 extra axiom: 1592 of 8034; ended 13 Dec 02:03:01). OUT ~/.config/fc1dev/scratch/xfer105/<T>_k2_all. Not used yet: the replay gain was one goal in 60.

**Hard replay at 300 s (13 Dec 03:52:45).** The 24 replay goals both arms failed at 60 s (rpA, rpB; xfer105/R1hard24.txt), arms A and
B as before at --time 300 (600,000 critical pairs), -j 1 each, GHCRTS=-M1536m (the climber's R1dist finals hold most of
memwatch's 45 GB; a run that hits the heap ends in both arms alike). OUT xfer105/hpA, hpB. Does B prove more of the hard ones?

**Hard replay result (ended 13 Dec 07:13:58): A 5 of 24, B 6 of 24;** both 5, only A 0, only B 1: R1dist_to_aa1__goal_660 (A NO at 589.51 s, B 416.86 s), whose proof uses
14 re-proved lemmas among its 42 lemma axioms. On the 5 both proved, A was faster on 3, B on 2. **Both replays together:
B proved 2 goals A did not (597, 660), A none that B did not;** each extra proof leans on the re-proved lemmas. Small (2 of
84 goal runs) but one-sided, and it is the only new lemma source for R1dist_to_aa1, whose 2,560 s finals in exp106 have all
failed. Next: give the climber's finals of the three originals these lemmas, with a trust record for each (its re-proof from
the target's axioms).

**exp105b: the climber with the re-proved lemmas (climb.py 2677414 from 08:22:25 13 Dec).** exp/xferpool.py stage/install
put R1dist_to_aa1's re-proved lemma goals in loops/CLS71: 1,148 goals, 430 not unit equations, 5 already in the pool, so 713
rows true_200..true_912 in true_pool.tsv with source column 'xfer105' (no goal, so neither --true-ab arm picks them on its own:
tagged with goals they had taken a median 60 of the near arm's 60 slots), fillprem.tsv rows with no premises (each was proved
from R1dist's axioms alone; trust.py then trusts it at once), and loops/CLS71/xfer105.tsv naming each validation output.
climb.py --xfer sets/xfer105R1.map (new, 13 Dec) adds to each listed target its own labels (its 30 nearest re-proved goals
that made rows, 7-27) after the usual 60 pool lemmas and the class lemmas, as the replays' arm B. Checked: 632's and 647's
first problems hold all 22 and 16 of theirs. Launch (abs/cls71x.sh = cls71w plus XFER):
`XFER=sets/xfer105R1.map FIRST=sets/xfer106first.re RECLIMB=sets/xfer106.re EXCLUDE=sets/cls71f.excl J=5 FINAL=2560 FINAL_CPU=7200 MORE=1 CHANGED=0 TCLASS=40 TSUB=1 HEAP=12g bash abs/cls71x.sh`
(exp/xferlist105.py: sets/xfer106.re = exp106's 341 goals without a final, then R1dist's 28 with one; FIRST = R1dist's 61,
the 33 without an exp106 final first by climb.py's fewest-finals order). Comparison: exp106 gave R1dist 0 of 28 at the same
rung; the 28 again are a same-goal pair. Log line 7239 and climb.tsv row 65,580 on.

**Replay for nslm_to_aa1 and nsmr_to_aa1 (13 Dec 09:53:09).** Before any climber gets their pools: the same 60 s replay
as R1dist_to_aa1's on the 60 highest-numbered solved goals of each (nslm 1259-1425, nsmr 824-938; xfer105/NSreplay.txt),
arm B with the 30 nearest re-proved lemmas (xfer105.py lemmas T T_k2_all 30 loops/TRUSTNOW/t2213.trusted --goals;
NSreplay30.lemmas; goal 1262's problem: 23 lemma_xfer of 63 lemma axioms in B, 40 in A). COMMON: --only NSreplay.txt --all
--proved --trusted t2213 --knn 30 --sibs 10 --time 60 -j 2 --twee twee-e61v, --args "--max-term-vars 16
--ground-joining-branch-limit 100 --conditional-encoding fresh", GHCRTS=-M1g (the climber's 5 R1dist finals hold about
36 GB; abs/memstage.py pauses one at 41 GB), nice 5. OUT xfer105/nsA, nsB. B proves more, or none fewer?

**nslm/nsmr replay result (ended 10:38:12): A 46 of 120, B 47 of 120** (nsmr_to_aa1 A 27 B 28; nslm_to_aa1 A 19 B 19; ); both 45, only A 1: nslm_to_aa1__goal_1263 (A 11.22 s, B NO at 93.43 s) only B 2: nslm_to_aa1__goal_1272 (A NO at 48.11 s, B 24.53 s) nsmr_to_aa1__goal_917 (A NO at 79.14 s, B 57.09 s) 
B's proofs of them use 6 and 15 re-proved lemmas. On the 45 both proved, A was faster on 29, B on 15.
**Three replays together: B alone 4 (R1dist 597, 660; nslm 1272; nsmr 917), A alone 1 (nslm 1263).** A complementary member,
not a lever: the climber gets nslm_to_aa1's and nsmr_to_aa1's re-proved lemmas too, at the restart after the current batch.

**Pools for aK2_eq_aK3_m and ns_to_aa1_c (13 Dec 10:52:17).** The next originals by goals in the climber's list after the
three (R1dist 56, nslm 153, nsmr 51 at the 12:25 restart; then aK2_eq_aK3_m 23, ns_to_aa1_c 20, the rest at most 7 each):
xfer105.py pilot T 2 100000 OUT --time 5 -j 3 each (nice 5; spare cores beside the climber's 5 finals, load 11).
OUT xfer105/<T>_k2_all. Into the climber at a later restart, as nslm's and nsmr's.

**exp105b so far (to 12:26:26): 0 proved in 9 R1dist finals with re-proved lemmas** (goals 647 632 608 628 623 637 658 651 662; 8 at the 7,200 s
CPU cap, 647 at its abstract-time budget; exp106 at the same rung without them: 0 of 28). Memory as exp106's: about 7.3 GB
each at the cap; memstage never paused one.

**exp105c: nslm_to_aa1's and nsmr_to_aa1's re-proved lemmas too (climb.py 2725379 from 12:26:28).** exp/prod/side/restart107.sh
waited for the batch (ended 12:26:25), stopped memstage and the climber, staged and installed nslm (1,482 lemma goals: 558 not
unit equations, 7 already in the pool; 917 rows true_1110..true_2026, 141 source targets) and nsmr (901: 325, 8; 568 rows
true_717..true_1284), map sets/xfer105.map = R1dist's 61 + nslm's 153 + nsmr's 51 targets (the climber's log: "--xfer:
265 targets, 4038 extra pool lemmas"; per target median 14 for nslm, 17 for nsmr). abs/cls71y.sh is cls71x with
--true-pool "${TPOOL:-2000}", TPOOL=4000: nslm's pool would reach 2,027 labels, past the 2,000 at which climb.py keeps no
new fill lemma. Lists: exp/xferlist105.py sets/xfer106.re 65580 NONE sets/xfer107.re (360: the goals without an exp105b
final), FIRST sets/xfer107first.re (R1dist's 52). R1dist 669's final ended at 12:26:25 but the climber was stopped 1 s later,
before it wrote the row: the result is lost and 669 reran (the restart waited for the PIDs, not the rows). Log line 7258 and
climb.tsv row 65,637 on; memstage 2725382.

**exp105d plan (13 Dec, the 13:22 check): R1dist_to_aa1 last.** R1dist is 0 of 37 at the 2,560 s rung (exp106 28 without
re-proved lemmas, exp105b 9 with), and its 52 goals first would hold the climber about 20 h. Over all of CLS71's finals:
nslm_to_aa1 47 of 1,384, nsmr_to_aa1 25 of 587, ns_to_aa1_c 6 of 149, aK2_eq_aK3_m 4 of 212, R1dist_to_aa1 13 of 517.
exp/prod/side/restart108.sh, at the end of the current batch (it waits for the five finals' rows, a THM final's direct row
too, then 20 s: the lesson of 669), restarts with FIRST = every goal but R1dist's (so they come last) and, when their
validations have ended, aK2_eq_aK3_m's and ns_to_aa1_c's re-proved lemmas (map sets/xfer108.map).

**ns_to_aa1_c's pool (ended 13 Dec 13:30:47):** 2036 of 9548 re-proved (1 extra axiom: 1527 of 6861). OUT xfer105/ns_to_aa1_c_k2_all.

**aK2_eq_aK3_m's pool (ended 13 Dec 14:24:12):** 2033 of 11335 re-proved (1 extra axiom: 1378 of 7292).

**exp105d launched (climb.py 2761413 from 14:52:38).** R1dist with re-proved lemmas ended at **0 of 14** (exp105b 9, exp105c 5:
four at the 7,200 s cap, 629 stopped by hand at 8,730 s since the restart waited on it while 4 new R1dist finals ran; its NO row
was written). restart108.sh waited for the five rows (written by 14:52:34:), then: aK2_eq_aK3_m (443 lemma goals: 174 not unit, 1 in
the pool; 268 rows true_200..true_467) and ns_to_aa1_c (458: 198, 1; 259 rows true_94..true_352) installed; map sets/xfer108.map
(309 targets; the log: "--xfer: 309 targets, 4784 extra pool lemmas"); RECLIMB sets/xfer108.re (355), FIRST sets/xfer108first.re
(its 308 goals not R1dist's). aK2_eq_aK3_m 323's and 299's first finals hold all 19 and 21 of theirs. Log line 7272 and
climb.tsv row 65,666 on; memstage 2761414.

**Pools for ns_to_aa1_b, lra2aa, nsmr_to_aK1, aK2_eq_aK3_a (13 Dec 15:22:19).** The next originals in the climber's list (7, 6,
5, 5 goals): xfer105.py pilot T 2 100000 OUT --time 5 -j 2 each, nice 5, on the cores the memory-bound climber leaves (load
9.5 at the 15:22 check). For a later restart, if the climber's finals with re-proved lemmas show any gain by then.

**ns_to_aa1_b's pool (ended 13 Dec 19:41:14):** 2070 of 9882 re-proved (1 extra axiom: 1591 of 7328).

**lra2aa's pool (ended 13 Dec 20:45:24):** 2864 of 12253 re-proved (1 extra axiom: 2234 of 9113).
**nsmr_to_aK1's pool (ended 13 Dec 20:51:43):** 2293 of 11667 re-proved (1 extra axiom: 1592 of 8034).
nsmr_to_aK1 has nsmr_to_aa1's axiom set (lemmas.axiom_set of goal 1 equal): its candidates and verdicts are row for row nsmr_to_aa1's (sorted pilot.tsv columns 1, 2, 4 identical), so the 5 s abstract-time runs are deterministic.

**aK2_eq_aK3_a's pool (ended 13 Dec 20:53:35):** 1746 of 11148 re-proved (1 extra axiom: 1161 of 7102).

**exp105d ended at 0 of 15 finals (to 21:24:24); the climber restarted for exp107** (notes/2026-12-13-final-cap.md) with
the four new pools too: ns_to_aa1_b 90 rows (true_159..true_248), lra2aa 108 (true_84..true_191), nsmr_to_aK1 78
(true_331..true_408), aK2_eq_aK3_a 77 (true_360..true_436); sets/xfer109.map, 332 targets ("--xfer: 332 targets, 5160 extra pool
lemmas"). Finals with re-proved lemmas so far: 0 of 29 (R1dist 14, exp105d 15); exp106 without them, same rung: 1 of 32.
