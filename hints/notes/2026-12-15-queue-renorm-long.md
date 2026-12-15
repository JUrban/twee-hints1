# exp113: where a long final's CPU goes, and queue renormalisation in long finals (15 Dec, launch)

**Question.** exp107b's B and exp111's D' (same final: nslm_to_aa1 1335 from gc107b/cmd, --max-cpu 2400) both stopped at
exactly considered=1,620,026 rules=88,929, 381 s and 260 s of CPU past the cap (user+sys 2,781 and 2,660 s), while A, C, D
and E stopped within 8 s of it (2,406-2,408 s) at other counts (1,401,296-1,824,894). twee checks --max-cpu once per main
loop iteration, after its housekeeping tasks (src/Twee.hs, loop): so one iteration ending at 1,620,026 took at least 260 s,
the same in both runs (the search is deterministic). A candidate: the queue renormalisation task (simplifyQueue every 10
abstract s once --cp-renormalise-threshold 20% of the queue can be simplified), which is free in abstract time
(--queue-cost 0, production's and the climber's) so its 5% budget never binds; on a queue grown from 1.6M considered pairs
one pass may be long. exp26 (notes/2026-11-19-queue-renorm-ab.md) turned it off in production's short deep runs: 9-25%
less CPU a run, proofs per CPU h about even after the goal-split correction. The climber's 2,560-5,200 s finals were never
measured.

**Set and command.** exp/progress113.sh (abs/progress113.sh), both arms at once, nice 5, 2 CPUs about 40 minutes:
P: gc107b/cmd + `--progress 5` (a PROGRESS line every 5 abstract s: cps, rules, active, queue, cpu, t_queue, t_inter,
t_goals, t_hints), GHCRTS -M12g -F1.25; Q: the same + `--cp-renormalise-threshold 1000`. Outputs in
~/.config/fc1dev/scratch/gc113.

**Reading.** P: the share of CPU in each task, and the PROGRESS gap around considered 1,620,026 (which step it was).
Q against P: considered at the cap (search per CPU second); the search differs (renormalising rescores pairs), so the
proof question needs replays of the rung's proved finals with and without (the next step if Q is much faster).

**Replays need the finals' inputs.** climb.py deletes a final's problem (.l.p) and hints files after the run: of the rung's
22 proved finals since 7 Dec (climb.tsv rows 60,884-68,012) none can be replayed exactly. exp/finalsnap.py (abs/, PID
3410368 from 17:02:01 on 15 Dec) copies every running final's loops/ files and args into /project/hintwork/finalsnap/<DIR>/
<goal>.<pid>/ (about 0.5 MB a final; CLS71 and Z9T_CL), so from now on a proved final can be rerun under a twee variant.

## Partial reading of exp113's P (17:18, 1,042 s CPU) and exp114 (launch)

From P's PROGRESS lines (a script over gc113/P.out): renormalisation passes at considered 20,005, 80,006, 180,006 and
480,012 took 5.5, 16.1, 31.5 and 105.8 s, 12.1-13.6 us per queued pair (queues of 0.44M to 7.8M). So the step that ended at
1,620,026 in B and D' fits one pass over a queue of about 20M pairs. Interreduction (cfg_interreduce_filter already on: only
actives a new rule's index matches are re-simplified, but every active's subterms are scanned) took 124.3 s over the 210
abstract seconds from 430,012 to 850,048 (0.59 s per pass at 40,909-60,310 rules); the main step 680 s of 1,042 (799 us per
considered pair). At that point: queue 15%, interreduction 19%. Both tasks run every 10 and every 1 abstract second
because the abstract clock does not move while they run: their 5% budgets bind only through a reported cost (Task.hs), which
renormalisation has as --queue-cost (default 0) and interreduction did not have at all.

**twee-e61w** (branch e61-cost, fdf7aee in /project/hintwork/tw61l, from e61v 7712a7b; /project/bin/twee-e61w): `--inter-cost K`
charges an interreduction pass K critical pairs per active (default 0: unchanged; with the defaults its first 18,582 given
clauses on this final equal exp107's A, a 60 s check), and configIsComplete also requires --max-cpu 0 (the latent bug: a
--max-cpu run without --max-time that hit the cap could report CounterSatisfiable). Calibration from P: 0.59 s / about 50k
actives = 11.8 us an active, 0.015 considered pairs at 799 us; a queued pair 13 us = 0.016.

**exp114** (exp/cost114.sh, started 15 17:22:04 by gc114/run.log; ~/.config/fc1dev/scratch/gc114): the same final, R:
`--inter-cost 0.015`, S: R + `--queue-cost 0.016`, against P. Reading: considered at the cap, the task shares, the given
sequences' first difference.
