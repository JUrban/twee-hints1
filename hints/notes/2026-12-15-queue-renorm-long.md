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
