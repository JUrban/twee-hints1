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
