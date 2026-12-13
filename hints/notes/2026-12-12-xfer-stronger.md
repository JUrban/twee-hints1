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
