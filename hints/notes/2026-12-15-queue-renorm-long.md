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

## exp113 result (17:00:36-17:42:37; gc113/P,Q .out .time .rts; ratios by a script over the PROGRESS lines)
```
P (production):           considered 1,620,026 (GaveUp), user+sys 2,528.6 s, peak RSS 2,633,344 KB, MUT 2,228 s, GC 300 s
                          last PROGRESS 1,610,157 at 2,143.9 s: queue 17.0%, interreduction 20.6%, goals+hints 0.7%,
                          main step 821 us a pair; 61,798 actives, queue 24.3M pairs
Q (never renormalised):   considered 2,245,428 (GaveUp at the cap), user+sys 2,407.8 s, peak RSS 2,701,440 KB, MUT 2,065 s,
                          GC 343 s; last PROGRESS 2,240,272 at 2,394.5 s: interreduction 26.0%, goals+hints 0.9%, main step
                          780 us a pair; 66,257 actives, queue 38.7M pairs
considered at equal CPU, Q/P: 500 s 1.27, 1,000 s 1.23, 1,500 s 1.46, 2,100 s 1.27
interreduction per abstract second, second half: P 0.65 s (40,769-61,798 actives), Q 0.54 s (38,949-66,257)
```
P stopped at 1,620,026 for the third time (B, D', P): its last PROGRESS line leaves 385 s to the end, one renormalisation pass
over 24.3M pairs at 13 us a pair (316 s) plus the step. **Renormalising costs a long final 17% of its CPU and a quarter
less search; never renormalising keeps the same peak memory** (the queue's pairs are compact; 38.7M of them) and the same
main-step cost per pair. Whether the changed order proves as much is the open question (exp26 in short runs: even).

## exp114 at 1,500 s CPU and the exp115 decision (17:47)

R (--inter-cost 0.015) at 1,364.8 s: 970,017 considered against P's 940,067 at 1,359.8 s (+3%), interreduction still 17% of
its CPU: with the budget binding the passes are about 6 times rarer but each costs more, so interreduction's work is the
backward simplification itself (each new rule's touched actives), not repetition. --inter-cost is not worth using.
S (+ --queue-cost 0.016): 1,150,048 at 1,196.5 s (t_queue 39 s), then between 1,150,048 and 1,210,048 one pass over 18.4M pairs
(t_queue to 290 s): Task.hs checks the budget before a pass and charges its cost after, so the accrued 5% budget lets one huge
pass through mid-run, after which none fits. So a budget does not avoid the long passes; never renormalising does.

**exp115: an A/B of never renormalising in the climber's finals.** CLS71 restarts as abs/cls71z.sh (cls71y + `--final-args-ab
"--cp-renormalise-threshold 1000"`, climb.py b02c1d2): the targets with crc32("args:"+target) odd get it in their final and
direct runs (the same arm as exp26's B in production's deep runs, which has run since 19 Nov). Script
~/.config/fc1dev/scratch/restart115.sh (exp/restart115.sh): waits for the rows of the six oldest running finals by goal name
(nsmr_to_aa1 901, 902, 903, aa2_12 355, aa3_45 359, nsmr_to_aa1 631; climb.tsv from row 68,330), stops memstage and
climb.py 2914965, kills the young finals (nil3_25 471, nil3_31 485 and any started meanwhile) by PID, then
xferlist105.py sets/xfer110.re 66020 NONE sets/xfer115.re (a dry run gave 113 goals, 61 in the new arm; the six finishing
drop out), FIRST without R1dist as before, everything else as restart110. Readings: proofs per final by arm; considered
pairs per CPU second by arm (from the finals' given counts); and for each proof in either arm, a paired replay of its
finalsnap inputs under the other arm's args.

## exp114 result (17:22:04-18:02:04; gc114/R,S; the table by a script over the four arms' PROGRESS lines)
```
R (--inter-cost 0.015):                  considered 1,580,913 at the cap, user+sys 2,407.8 s, peak RSS 2,143,104 KB;
                                         last line: queue 26.3% (629.8 s), interreduction 17.1%
S (--inter-cost 0.015 --queue-cost 0.016): considered 1,842,474, user+sys 2,408.0 s, peak RSS 2,454,784 KB;
                                         last line: queue 12.1% (289.8 s, nearly all one pass), interreduction 19.2%
considered at equal CPU (P, Q from exp113):
  CPU   500: P   440,012  Q   560,031  R   410,006  S   430,019 | /P: Q 1.27, R 0.93, S 0.98
  CPU 1,000: P   810,048  Q 1,000,054  R   730,006  S   960,023 | /P: Q 1.23, R 0.90, S 1.19
  CPU 1,500: P 1,030,068  Q 1,500,203  R 1,080,018  S 1,210,048 | /P: Q 1.46, R 1.05, S 1.17
  CPU 2,100: P 1,560,155  Q 1,980,254  R 1,330,020  S 1,630,052 | /P: Q 1.27, R 0.85, S 1.04
```
One run per arm, two arms at a time on a loaded machine (load 17-34), so differences of a few percent are noise. R's changed
interreduction timing changed the search, and its passes fell at worse times (26% renormalising). **Never renormalising (Q)
is the only clear gain**, the exp115 arm. twee-e61w stays a test binary (its configIsComplete fix goes into the next
production build).

**Production's own A/B of the same arm** (exp26, since 19 Nov in deep runs of 40-320 s), read again after exp114 over rows
363,944-453,655 (exp/renormab.py; table in [2026-11-19-queue-renorm-ab.md](2026-11-19-queue-renorm-ab.md)): proofs a run 0.83%
against 0.85%, CPU a run 27.8 s against 34.4 s, 1.07 against 0.89 proofs per CPU h, the placebo (L0) 4% the other way.

**exp115 launch (restart115.log).** The six waited finals' rows by 18:35:35, all NO (nsmr_to_aa1 901 5,193 s, 902 5,729 s, 903
5,198 s, aa3_45 359 5,193 s, nsmr_to_aa1 631 5,198 s, aa2_12 355 5,893 s: two past the cap by 529 s and 693 s). climb.py 2914965
ended 18:35:36; killed by PID: nil3_25 471 (4,906 s CPU), nil3_31 485 (3,665), aK2_eq_aK3_gen 638 (2,355), aK2_eq_aK3_j 419
(1,675), aK2_eq_aK3_l 571 (1,046), aa_instances_4 372 (641), nil3_30 568 (268), a sketch run; no orphans. sets/xfer115.re 107
goals, xfer115first.re 60. **climb.py 3424397 from 18:35:37, memstage 3424398; CLS71.log line 7,549, climb.tsv row 68,372
on.** Checked on the first four finals: the arm-1 targets' twee args carry --cp-renormalise-threshold 1000, the arm-0 ones not.
Placebo before the switch (exp/abarms.py from row 66,020, the same split with no args): as before 3/113, extra args 1/102.

**First proof (22:44, row 68,663): aK2_eq_aK3_l 606, arm 0 (renormalising as before),** the final at 1,909.88 s (started 22:12:40,
finalsnap/CLS71/aK2_eq_aK3_l__goal_606.3451453), direct rerun 83.37 s; its 9th CLS71 final (the eight before, 26-7,004 s, all NO).
Trusted (t2252, 0 untrusted; 51,419). The paired replays from its snapshot started 22:52:57 (~/.config/fc1dev/scratch/rs115):
606.same (the same args: does a snapshot replay reproduce the proof?) and 606.noren (+ --cp-renormalise-threshold 1000).

**Paired replay 1, aK2_eq_aK3_l 606 (both 22:52:57 on, rs115/606.same and 606.noren; .time, the outputs' WORK lines):**
```
same args (renormalising):    THM at considered 2,075,937, rules 122,806; user+sys 1,980.5 s; peak RSS 2,659,328 KB
+ --cp-renormalise-threshold 1000: THM at considered 1,967,876, rules 105,877; user+sys 1,464.5 s; peak RSS 2,359,168 KB
given sequences: 245,610 against 211,752 lines, the first difference at line 6,650
```
The same-args replay reproduces the final's proof (the original: 1,909.88 s elapsed, on another load), so finalsnap replays are
faithful. Never renormalising proves it too, in 0.74x the CPU and 0.89x the peak memory, by a different search.

**Cap overruns by arm (16 Dec 01:52, a script over climb.tsv rows 68,372-68,869 and loops/memstage.log).** Finals over 5,300 s:
as before 6 of 16, never renormalise 6 of 18; most were paused by memstage (elapsed counts the pause). Unpaused: as before 4
(5,307-5,640 s, one renormalisation pass's size), never renormalise 1: **nsmr_to_aa1 916 at 6,937 s (row 68,824, started 15 Dec
23:46:04), 1,737 s over with no pause and no renormalisation.** Replay from finalsnap/CLS71/nsmr_to_aa1__goal_916.3463464 with
`--add="--progress 5"` (rs115/916.prog, 16 Dec 01:53:28 on): which step takes the time past the cap (interreduction, GC, or wall
time the CPU clock does not see)?

**16 Dec 02:52: 916's replay is stuck, not slow** (rs115/916.prog, PROGRESS deltas by awk): 10,000 pairs considered in 12-28 s
each up to 760,034 (967 s CPU, interreduction 313.5 s, queue 0.14 s), then 760,034-770,034 in 1,003 s (interreduction +0.7 s), then
no PROGRESS line in the next 1,570 s CPU at 2.9 GB (no heap ceiling; not 908's divergence, which --max-term-vars 16 stops). One
step of the main loop takes thousands of seconds, and --max-cpu is checked only between steps. perf gets no samples in this
sandbox and gdb may trace only its own children (ptrace_scope 1), so **exp/stallgdb.sh** reruns a snapshot as gdb's child
(without --quiet: the rules are printed) and samples it by SIGUSR1: PC and 200 words of the Haskell stack (%rbp), resolved
offline by **exp/stallsyms.py** (nm -n, nearest symbol below). Launched on 916 (rs115/916.gdb.gdb.log: gdb 3488063, twee 3488076 at 16 02:58:14; every 30 s from 900 s).

## The next run (16 Dec plan, 08:54; abs/cls71aa.sh, exp/restart116.sh)

**Decision: never renormalise in every CLS71 final.** exp115's counts are too small to read (as before 1/16, never renormalise
0/18 at 01:52), but the rest of the evidence points one way: 1.23-1.46x the critical pairs at equal CPU with the same peak
memory (exp113), 606's proof replayed in 0.74x the CPU (paired replay 1), production's deep-run A/B since 19 Nov 1.07 against
0.89 proofs per CPU hour, and no renormalisation passes past the CPU cap. Each proof of the next run gets a paired replay with
renormalising (finalsnap + exp/replaysnap.py --drop=--cp-renormalise-threshold), so a proof the old arm would miss shows.

**Rounds.** climb.py --reclimb-rounds (d951ae6): when no list goal is left to start, the list files are reread and a new round
starts (--reclimb-more 1 from then); --final-args ARGS (1b718c2) for every final. abs/cls71aa.sh = cls71z + both.
exp/roundlist116.py writes sets/cls71rounds.re (every unsolved goal outside sets/cls71f.excl: 356 in a test) and
sets/cls71roundsfirst.re (xfer115's goals without a final since row 68,372: 34 in the test).

**exp/restart116.sh** (PID 3534872, log loops/restart116.out) waits until xfer115 has no goal left to start (26 at the start),
then for the rows of the finals past 2,600 s CPU by goal name, stops memstage 3434222 and climb.py 3424397, kills the young
finals, writes the lists and launches cls71aa (FALL="--cp-renormalise-threshold 1000", ROUNDS=1, J=8, FINAL=2560, FINAL_CPU=5200,
MORE=1, XFER=sets/xfer109.map, TPOOL=4000, TCLASS=40, TSUB=1), then memstage 41/39.

**12:52: restart116 would never have fired.** Its "left to start" count included sets/cls71f.excl's 9 goals of xfer115
(aK2_eq_aK3_m 301, nslm_to_aa1 1079/1084/1086, R1dist_to_aa1 520/523/532/567/577), which CLS71 never runs, so it stayed at 9
while two of CLS71's eight slots were already idle. Stopped (12:52:41) and replaced by exp/restart116b.sh (the same plus the
exclude list; PID 3564878 from 12:52:49, log loops/restart116b.out): nothing left to start at once, waiting for the rows of the
5 finals past 2,600 s CPU. exp/roundlist116.py's first list now leaves the excluded goals out too.
**Launched 13:25:50** (loops/restart116b.out): the five finals' rows (all NO), climb.py 3424397 ended with no row lost and no
orphan; sets/cls71rounds.re 356 goals, sets/cls71roundsfirst.re empty (every xfer115 goal had its final); **climb.py 3569473,
memstage 3569479; climb.tsv row 69,130, CLS71.log line 7,656 on.** Its finals carry --cp-renormalise-threshold 1000 (checked in
ps at 13:26:44), its sketch and fill runs do not. Five finals started at once (the final-only arm), so their memory peaks together:
memstage (41/39) pauses, as on 15 Dec 19:40, but adopts and resumes now.

**Paired replay 2, TLRproperties_2 384 (exp112's final, the old arm: renormalising; ~/.config/fc1dev/scratch/rs116/384noren, 16 Dec 15:24:10-15:34:45,
from finalsnap/Z9T_CL/TLRproperties_2__goal_384.3572542 with `--add="--cp-renormalise-threshold 1000"`; figures by a script over the WORK line and .time):**
```
the final (renormalising):         THM at 5,190.56 s elapsed (unpaused), 10 s before its 5,200 s cap
+ --cp-renormalise-threshold 1000: THM at considered 597,614, rules 61,997; user+sys 636.8 s; peak RSS 1,402,240 KB
```
Never renormalising proves it in about 0.12x the time. The final's own considered count comes from proofq's rerun of it with
proofs on (PID 3582925, the same args). Proof time is chaotic in the search order, so one pair is not a rate, but both pairs so far
favour the never-renormalise arm (606: 0.74x).

**16 Dec 16:22: memory.** The round's eight finals started within minutes of each other (13:25 and, after the 14:39-15:04 pause
cascade, again together), so they peak together; with production's cascade awake after the 384 chain (three deep runs) and
proofq's rerun of the 384 final (3.7 GB), memwatch killed a production run at 15:54:12 (aK2_eq_aK3_m 360, 4.3 GB; total over 45 GB),
and at 16:22 memstage had six CLS71 finals stopped (about 26 GB held: a stopped twee keeps its memory) with the total at 43-44.5 GB.
I ended the youngest stopped final, nslm_to_aa1 1303 (3,053 s CPU, 3.5 GB; SIGTERM then SIGCONT at 16:23:08): climb.py wrote
its row (NO, 3,397.28 s, row 69,226) and started the next goal; total 40.2 GB. A memwatch kill would have taken the largest, the
running R1dist_to_aa1 623 at 4,417 s. Pausing stops growth but frees nothing: when the finals are in step, ending the youngest is the
cheap way out, and its replacement starts small, which staggers the round.

**Correction (16:52).** memwatch killed R1dist_to_aa1 623 anyway at 16:31:23 (5.8 GB, 4,833 s CPU, stopped by memstage at 16:29:16;
the others' growth took the total past 45 GB). Ending the youngest was the wrong rule: what a kill loses is the final's remaining
search, not its past CPU (proofs came at 1,910, 3,453, 4,711, 4,977 and 5,190 s, so any second is about as likely), and 623 had
about 370 s left where 1303 had about 2,150 s. memwatch's choice, the largest, is usually the final nearest its cap: the cheaper
victim. memwatch's kills since 15 Dec (by a script over memwatch.log): 3 on 15 Dec (1 CLS71, 2 Z9T), 2 on 16 Dec (1 CLS71, 1 UL),
too few to change the policy; if they grow, fewer finals (J 7) beats any choice of victim.

**Paired replay 2, the old arm's own rerun.** proofq's rerun of the 384 final with the same args (proofs printed) ended NOPROOF at
5,474.18 s elapsed (loops/Z9T_CL/proofq.log, 16:47:29): the final's proof came 10 s before its 5,200 s CPU cap, and at today's load
a rerun gets fewer pairs per CPU second. Pairs, not seconds, compare the arms: rs116/384same replays the final's args with --cpu
9000 (PID 3598400 from 16:53:18) to read the renormalising arm's considered count at its proof, against 597,614 without renormalising.
**17:21: stopped.** My 50 GB alert fired (all mine 50.6 GB, twee 44.9 GB, at memwatch's line): production's cascade had four deep
runs (one 5.1 GB after 522 s CPU) beside CLS71's eight finals, exp112's two and this replay (2.0 GB). The replay is the least
important, so it was ended at 1,682 s CPU (files kept as rs116/384same-stopped*); twee total 38.6 GB after. Rerun it when
production's cascade is quiet again.
**18:22:17: rerun** (production idle since 17:57, twee 30.1 GB, nothing stopped): rs116/384same again, the same command (cmp of the .cmd files), PID 3610866.

**Memory per CPU hour by arm (16 Dec 19:52; a script over loops/memstage.log's stop events of finals past 1,500 s CPU, RSS / CPU;
the arm by climb.py's args_arm, crc32("args:"+goal) odd = never renormalise in cls71z, all never in cls71aa):** cls71z renormalising
2 events, median 3.78 GB per CPU hour; cls71z never 5, median 4.05; cls71aa never 32, median 4.17 (1,813-4,833 s CPU). No sign that
never renormalising grows faster (exp113: the same peak at equal CPU), so today's pressure was the in-step round start and
production's cascade, not the arm: about 4 GB per CPU hour gives about 5.8 GB at the 5,200 s cap, about 2.9 GB on average for
staggered finals, about 26 GB for the nine.

**Paired replay 2 complete (rs116/384same, 18:22:17-19:53:26; figures by a script over the WORK lines and .time):**
```
same args (renormalising, --cpu 9000): THM at considered 2,183,623, rules 190,542; user+sys 5,489.5 s; peak RSS 5,782,784 KB
+ --cp-renormalise-threshold 1000:     THM at considered 597,614, rules 61,997; user+sys 636.8 s; peak RSS 1,402,240 KB
never/renorm: pairs 0.274, rules 0.325, CPU 0.116, peak 0.242
```
The same-args replay reproduces the proof (the final's was at 5,190 s elapsed; this one at 5,489.5 s CPU on today's load, past
the 5,200 s cap, which is why proofq's capped rerun missed it). Never renormalising reaches it by a different search: 0.27x the
pairs, so not the same order run faster (606: 0.95x the pairs, 0.74x the CPU). Two pairs, both for the never arm; both climbers
now run it in every final.

**(17 Dec 08:22:51) CLS71's yield, read again (a script over climb.tsv's final rows).** The current round (from row 69,130):
97 finals, 0 proofs, 143 final hours; by 5,000-row bins since row 45,001:
45,001-50,000: 35 in 545 finals, 7.0 per 100 final h; 50,001-55,000: 29 in 570 finals, 7.4 per 100 final h; 55,001-60,000: 3 in 469 finals, 0.8 per 100 final h; 60,001-65,000: 16 in 508 finals, 1.9 per 100 final h; 65,001-70,000: 7 in 518 finals, 0.8 per 100 final h. Since row 55,001 by family: nslm_to_aa1 9 in 606 (878 h), nsmr_to_aa1 2 in 224 (325 h), R1dist_to_aa1 2 in 215 (335 h); the families with under 30 finals together 13 proofs in 316 h.
So the small families yield about 4 times more proofs per final hour than nslm_to_aa1 (whose rate is near the all-finals
average only because it dominates it). Not a reordering lever: of the 253 goals the round has left, 47 are in those
families, and each has had at least 8 CLS71 finals (their proofs came from goals tried fewer times); climb.py already takes goals
with fewer finals first. The yield falls because the frontier is harder. Order kept; each proof still wakes production's cascade
(384: +8).

**(17 Dec 14:14:05) Proof: R1dist_to_aa1 651, listened in CLS71's final of R1dist_to_aa1 460** (the round's first proof, after 128 finals from row 69,130). The final (never renormalising, from 17 Dec 11:22:28, finalsnap/CLS71/R1dist_to_aa1__goal_460.3744949) carried 59 listened goals of R1dist_to_aa1 (--listen 300, --listen-dist 100000); it ended NO for 460 at 5,206.79 s, and 651's rerun as a real goal printed its proof in 3,559 s (climb.tsv row 70,406). Trusted (loops/TRUSTNOW/t1355: 51,429, 0 untrusted); production's cascade woke (4 runs at 13:52). Paired replay: exp/replaysnap.py on the snapshot with --drop=--cp-renormalise-threshold (rs116/460ren, from 13:55:37): does the renormalising arm listen 651 too?
Renormalising arm (rs116/460ren, 13:55:37-15:22:21): CPULIMIT, GaveUp, considered=2243664 rules=170970, user 5158.70 s, peak RSS 4849152 KB, and no SOLVEDGOAL line
(twee-e61v reports a proved listened goal by one without --multi-goal: Twee.hs checkGoals, isListened): 651 not proved. Its
control, the same args (rs116/460same, from 15:23:16), shows whether the original's listened proof reproduces and at how many
considered pairs.

**(17 Dec 16:16:04) Proof: nsmr_to_aa1 766 by CLS71's final** (never renormalising, from 17 Dec 15:27:04, finalsnap/CLS71/nsmr_to_aa1__goal_766.3777548) at 822.59 s (row 70,568; direct rerun 170.64 s); its 8 earlier finals (rows 32,433-67,170, before exp115, so all renormalising; hints 3657 in the last against 3704 now) failed. Paired replay (rs116): renormalising (--drop=--cp-renormalise-threshold) THM at 180,177 considered, 194.07 s user, peak 504,448 KB; its own args THM at 722,448, 764.01 s, 1,602,944 KB. So the changed inputs (kNN lemmas and hints since row 67,170; its 30 sibling lemmas were all proved before) decided it, and the old arm would have been about 4 times quicker here (in pairs): 766 is the first pair to favour renormalising (606: never 0.95x the pairs; 384: never 0.27x, renormalising only past the 5,200 s cap), 651 pending its control (rs116/460same). Trusted: loops/TRUSTNOW/t1552, 51,430, 0 untrusted.

**(17 Dec 16:50:18) 651's control (rs116/460same, 15:23:16 on):** its own args reproduce the listened proof, `SOLVEDGOAL listen_R1dist_to_aa1__goal_651 considered=2,050,112`, then CPULIMIT at 2,747,853 considered (5,158.92 s user, peak 5,941,376 KB); renormalising reached 2,243,664 (5,158.70 s, peak 4,849,152 KB), past that point, with none. So 651 is a proof only never renormalising found. All four pairs, by pairs considered (never against renormalising): 606 both (0.95x), 384 both (0.27x; renormalising only past the 5,200 s cap, at 5,489.5 s CPU), 766 both (4.01x: renormalising quicker), 651 never only. Within the finals' cap: 2 proofs only never renormalising finds (384, 651), 2 both (606, 766), none only renormalising. In 651's pair never renormalising also considered 1.22 times the pairs in the same CPU.

**(17 Dec 18:57:15) Proof: lra2aa 416 by CLS71's final** (a holdout goal; never renormalising, from 17 Dec 18:37:50, finalsnap/CLS71/lra2aa__goal_416.3801861) at 225.11 s (row 70,650; direct rerun 125.12 s); its 8 earlier finals (rows 33,438-67,201, all before exp115 and so renormalising, up to 7,699.03 s) failed, the last six with the same 560 hints. Paired replay (rs116, from 18:52:15): its own args THM at 416,118 considered (268.97 s user, peak 747,252 KB); renormalising (416ren) running. Trusted: loops/TRUSTNOW/t1852, 51,431, 0 untrusted; holdout 5845.

**(17 Dec 19:05:49) 416's pair complete:** renormalising (rs116/416ren) THM at 770,929 considered (795.65 s user, peak 1,262,464 KB); never/renormalising: pairs 0.54, CPU 0.34, peak 0.59. Both arms prove it within the cap, so the 8 failed finals (6 with the same 560 hints) differ by other inputs (kNN lemmas). Five pairs now, by pairs considered (never against renormalising): 606 0.95, 384 0.27 (renormalising only past the cap), 766 4.01, 416 0.54 (all both arms), 651 never only.

**(18 Dec 05:13:07) Proof: lra2aa 431 by CLS71's final** (a holdout goal; never renormalising, from 18 Dec 04:21:11, finalsnap/CLS71/lra2aa__goal_431.3876270) at 70.50 s (row 71,056; direct rerun 62.44 s); its 8 earlier finals (rows 18,600-67,598, up to 5,314.66 s, hints 418, 529, 560) failed; this one had 900 hints and lemma_goal_416 among its 30 sibling lemmas (416 proved by CLS71's final 17 Dec 18:52). Paired replay (rs116): its own args THM at 119,087 considered (78.24 s, peak 366,464 KB), renormalising THM at 148,050 (135.32 s, 502,656 KB): never/renormalising pairs 0.80. Ablation: the same snapshot without the fof(lemma_goal_416) clause (rs116/431no416snap, 431no416) runs to a 1,200 s timeout (result below). Trusted: loops/TRUSTNOW/t0452, 51,432, 0 untrusted; holdout 5846.
**(18 Dec 05:22:59) 431's ablation:** without fof(lemma_goal_416) the replay ran from 05:02 to the 1,200 s timeout (timeout ended replaysnap.py and with it
the twee; its buffered output and /usr/bin/time's file are empty, no orphan): no proof in 1,200 s against THM in 78.24 s with the
lemma. So 431's proof rests on 416's, proved by the climber 10 hours earlier: a Veroff-style step from one proof to the next.

**(18 Dec 05:35:21) Proof: lraa2a 100 by CLS71's final** at 1,921.53 s (climb.tsv row 71,092; 200 hints; 8 earlier finals failed, rows 3,727-67,613, up to 7,187.18 s, 27-198 hints). The final had no snapshot: with no listened goals it ran on <goal>.p, and finalsnap.py took only <goal>.l.p. Fixed: finalsnap also takes a plain <goal>.p (one dot, so not a sketch) with --max-cpu 5200; restarted as PID 3886139 at 05:34:57; its first sweep took two more such finals then running (aK3instance 415, nil3_1K_f 420) and the direct rerun of lraa2a 100 (finalsnap/CLS71/lraa2a__goal_100.3882944, also copied by hand to rs116/100directsnap). The paired replay of lraa2a 100 uses the direct rerun's inputs, not the final's (rs116/100same with its own args).

**(18 Dec 06:39:13) lraa2a 100 counted** (no holdout goal): the direct rerun without the final's 34 fill lemmas ended NO at 5,185.78 s (row 71,141), so climb.py wrote the final's proof as a chain proof (row 71,142; solved.tsv at 06:38). lraa2a now has all 100 of its 100 goals. The direct rerun's inputs (rs116/100directsnap, no fill lemmas): renormalising THM at 230,055 considered (372.87 s); never renormalising (its own args, rs116/100same) still running past 2,898 s (result below). Trusted: loops/TRUSTNOW/t0638, 51,433, 0 untrusted; holdout 5846.

**(18 Dec 07:00:44) lraa2a 100's pair (the direct rerun's inputs, no fill lemmas):** never renormalising (its own args, rs116/100same) gave up at the CPU cap: 4,374,904 considered, 5,109.61 s, peak 7,629,440 KB (the climber's own direct rerun also ended NO at 5,185.78 s); renormalising (rs116/100ren) THM at 230,055 considered, 372.87 s, peak 836,816 KB: renormalising only. Tally of the seven paired replays of climber proofs (606, 384, 766, 416, 651, 431, lraa2a 100's direct inputs), within the 5,200 s cap: never renormalising only 2 (384, 651), renormalising only 1 (lraa2a 100 without its fill lemmas), both 4 (never/renormalising pairs 606 0.95, 766 4.01, 416 0.54, 431 0.80). The arms are complementary (portfolio rule): an option for CLS71's next round is to give a goal whose last final failed never-renormalising a renormalising final; the one renormalising-only case is a rerun without fill lemmas, not a final, so the evidence for finals is 2 against 0 so far. Not changed now (it needs a climber restart).

**(18 Dec 10:06:36) Proof: aK2_eq_aK3_m 409 by listening** (no holdout goal): CLS71's final of its sibling 322 (finalsnap/CLS71/aK2_eq_aK3_m__goal_322.3901527, from 07:31:26, never renormalising, 22 listened goals) printed SOLVEDGOAL for it at 1,999,214 considered; the rerun printed its proof in 2402s (proofs/aK2_eq_aK3_m__goal_409.listen); 322 itself NO at 5,200.06 s. 409's own 9 finals (up to 6,201.40 s, the last at 05:52 today) failed. Paired replay: the renormalising arm of 322's snapshot (rs116/322ren) from 09:52:45, to the cap (result below). Trusted: loops/TRUSTNOW/t0952, 51,434, 0 untrusted; holdout 5846.

**(18 Dec 11:19:39) 409's pair:** the renormalising arm of 322's snapshot (rs116/322ren) gave up at the cap: 2,243,161 considered, 5,179.27 s, peak 4,360,832 KB, SOLVEDGOAL lines 0 (none for listen_aK2_eq_aK3_m__goal_409); the never-renormalising final reached it at 1,999,214. Never renormalising only. Tally of the eight paired replays within the 5,200 s cap: never renormalising only 3 (384, 651, 409), renormalising only 1 (lraa2a 100 without its fill lemmas, not a final), both 4. For finals: 3 against 0.
Memory: at 11:18:44 memwatch killed production's L4 retry of aK2_eq_aK3_m 316 (6.2 GB, recorded NO at 1,142.22 s in r5/results.tsv): twee over 45 GB with production's 4 retries (409's cascade), CLS71's 8 finals and this replay (4.2 GB, CLS71's memstage counts only its own finals). A replay beside a production cascade takes production's room: start replays only with the twee total under about 35 GB, or after the cascade.
**(18 Dec 11:52:17) A second kill:** memwatch also killed production's L4 retry of aK2_eq_aK3_m 297 at 11:32:51 (6.3 GB, recorded NO at 791.19 s),
after my replay had ended: production's 409 cascade (three aK2_eq_aK3_m retries at 6.2-6.3 GB by ~800 s CPU) beside CLS71's finals,
of which memstage had paused 7 of 8; paused finals keep their RSS, so pausing makes no room. The cascade's other retries (296, 322, 331)
ended NO by 11:39. A memstage change worth trying: pause the youngest finals first and let the near-cap ones end (they free their RSS).

**(18 Dec 18:11:51) Proof: mbol_to_nil3 660 by CLS71's final** (no holdout goal; finalsnap/CLS71/mbol_to_nil3__goal_660.3964269, a .l.p final listening to 659, 655, aa3_45 359 and aa2_12 355, none proved; the plain <goal>.p snapshot .3970667 is its direct rerun) at 3,043.59 s (row 71,700): 525 hints as in its last six finals, but 30 fill lemmas where all 8 earlier finals (up to 7,938.17 s) had 0. The direct rerun without them NO at 5,184.21 s (row 71,796), so the fill lemmas carried the proof (a chain proof, row 71,797). mbol_to_nil3 has 644 of its 645 goals (left: mbol_to_nil3__goal_659). Trusted: loops/TRUSTNOW/t1754, 51,435, 0 untrusted; holdout 5846. Paired replay after production's cascade (memory).

**(18 Dec 18:12:37) Correction:** the 660 REPORT row and paragraph above first said the final ran on a plain <goal>.p; it ran on <goal>.l.p with four listened goals (the direct rerun is the plain .p). Corrected in place.
**(18 Dec 18:26:03) mbol_to_nil3 655, untrusted so far:** production proved it as a listened goal in a 33 s run of 659 (r5/results.tsv
"LISTEN in mbol_to_nil3__goal_659", t=1910900), a retry 660's proof set off; solved.tsv line 52,270, 51,436 solved. The trust run
loops/TRUSTNOW/t1822 leaves it untrusted (mbol_to_nil3 is an exposed original): its printed proof's six goal lemmas are trusted
but its 22 lemma_fill_N formulas match only fill lemmas of CLA67 and CLHL2 without a premise record (older than fillprem.tsv;
found with a debug copy of trust.py in the scratchpad). exp/fillcheck.py t1822 -j 2 --time 60 re-proves them from the original's
axioms and its trusted goals (loops/TRUSTNOW/fillcheck-1822.log, rows appended to fillcheck.tsv); then a trust run. Not in the
REPORT totals until trusted.
**(18 Dec 18:27:03) 655 trusted:** fillcheck.py proved 22 of the 22 fill lemmas from the original's axioms and its trusted goals (1-3 s each); the trust run loops/TRUSTNOW/t1826: 51,436 solved, 0 untrusted, holdout 5846.

**(18 Dec 19:39:38) 660's pair:** the renormalising arm of its final (rs116/660ren) gave up at the cap: 3,717,277 considered, 5,169.23 s, peak 3,455,872 KB, 0 SOLVEDGOAL lines; the never-renormalising final proved it at 3,043.59 s (no same-args control run: abstract time makes the final's search reproducible, and every earlier control reproduced). Never renormalising only. Tally of the climber finals' pairs within the cap: never renormalising only 4 (384, 651, 409, 660), renormalising only 0, both 4 (606, 766, 416, 431); plus lraa2a 100's no-fill rerun, renormalising only. Keep never-renormalising finals.

**(19 Dec 00:16:14) Proof: nil3_24 478 by CLS71's final** (no holdout goal; finalsnap/CLS71/nil3_24__goal_478.4016804, 6 listened goals) at 4,198.06 s (row 72,142): 1117 hints as in its last seven finals and 52 fill lemmas where all 9 earlier finals (up to 7,213.35 s) had 0; the direct rerun (no fill lemmas, 2522 hints with the final's proof steps) THM in 137.28 s. Third proof on 18 Dec where new fill lemmas carried a long-stuck goal (lraa2a 100, mbol_to_nil3 660). exp112's Z9T_CL final of it failed at 07:52 (row 4,201). nil3_24 has 470 of its 471 goals (left: nil3_24__goal_480). Trusted: loops/TRUSTNOW/t2352b (t2352 is a 23 Nov run: trust runs are named by HHMM only), 51,437, 0 untrusted; holdout 5846. Paired replay after production's cascade (memory).

**(19 Dec 01:02:06) memstage stalled CLS71:** from 00:35:49 to 00:59:03 its rule (stop the running final over 1,800 s CPU with the smallest RSS) stopped 7 of 8 finals, two of them at 5,183 and 5,500 s CPU (nslm_to_aa1 1404, 5.2 GB; 1398, 12.4 GB) that would have ended in seconds; stopped children keep their RSS, so the total stayed over the 39 GB resume line (with proofq's rerun of 478's final, 4.1 GB, and exp112's final) and CLS71 ran 1 final, my CPU 3.2. Resumed the two by hand at 00:59:03 (1404 ended at once; 1398 went on in its overrun step); memstage now never stops a child at NEAR (default 4,800) s CPU or more (abs/memstage.py = exp/prod/side/memstage.py); CLS71's restarted as PID 4037995 at 01:01:49 and adopted the 5 stopped finals. exp112's memstage (3608098) keeps the old code (one final at a time).
**(19 Dec 01:29:29) A long overrun:** nslm_to_aa1 1398's final (4022711) was still running at 7,307 s CPU, 2,107 s past the cap in one uninterruptible step, at 12.4 GB; ended by hand at 01:29:09 (row 72,240, NO). Of this run's 318 CLS71 finals, 5 took over 6,500 s wall (pauses included: nslm_to_aa1 1296, R1dist_to_aa1 662, nslm_to_aa1 1368, nslm_to_aa1 1404, nslm_to_aa1 1398); rare, so no watchdog for it.

**(19 Dec 02:56:56) 478's pair:** the renormalising arm of its final (rs116/478ren, started by a waiter once twee was under 30 GB) gave up at the cap: 2,862,158 considered, 5,177.28 s, peak 4,747,008 KB, 0 SOLVEDGOAL lines; the never-renormalising final proved it at 4,198.06 s. Never renormalising only. Finals' paired tally within the cap: never renormalising only 5 (384, 651, 409, 660, 478), renormalising only 0, both 4 (606, 766, 416, 431).

**(19 Dec 05:54:40) mbol_to_nil3 659, the family's last goal:** CLS71's never-renormalising final (19 Dec 02:40:25, listening to aa3_45 359 and aa2_12 355; snapshot finalsnap/CLS71/mbol_to_nil3__goal_659.4048080) proved it at 232.15 s with 3096 hints and 38 fill lemmas. 2,772 of the hints are the 2,775 steps of 660's proof (CLS71's final at 18 Dec 17:54); its 9 earlier finals had 469-578 hints and failed. The direct rerun without fill lemmas (3605 hints) gave up at 5,690.55 s, so it stands as a chain proof on the 38. Trust t0419 (19 Dec 05:53, 94 min under a saturated /project RAID: other users' writes at 67 MB/s, mine 0.6) has 0 untrusted; 51,438 solved, holdout 5846. mbol_to_nil3 is complete (645 of 645): 660 then 659, each proof hinting the next, the climb the hint loop is for.

**(19 Dec 06:10:07) 659's pair:** never renormalising (its own args, rs116/659same) THM at 400,356 considered, 232.50 s, peak 793,856 KB; renormalising (rs116/659ren) THM at 759,444 considered, 628.86 s, peak 1,344,896 KB: both, never/renormalising 0.53. Finals' paired tally within the cap: never renormalising only 5 (384, 651, 409, 660, 478), renormalising only 0, both 5 (606 0.95, 766 4.01, 416 0.54, 431 0.80, 659 0.53).

**(19 Dec 06:45:10) CLS71 restarted with changed contexts first (abs/restart119.sh):** production idled from 18 Dec 23:53 (its cascade reruns goals after a new proof in their original; 659 completed its family) and CLS71's second round began at about 06:00 with an empty first list, in its usual order (fewest climbs, nearest). nil3_24 480's last final began at 18 Dec 22:49:12, 44 min before 478's proof (23:33:39), with the same 1117 hints as its two before; 659 was proved by its 10th final, the first after 660's proof. exp/changedfirst.py lists the round list's unsolved goals whose original gained a proof (loops/UL/hints mtime) after their last final's input (CLS71/tmp mtime), nearest new sibling first; climb.py reads --reclimb-first only at a run's or round's start, so the restart: waited for the 2 finals past 4,000 s CPU (nil3_31 573 and nslm_to_aa1 1394, both NO, rows 72,482-72,483), killed 8 younger ones at 06:43:46 (nslm_to_aa1 1408 at 4,442 s CPU, aK2_eq_aK3_q 278, aK2_eq_aK3_gen 680, nslm_to_aa1 1441 and 1460, aK2_eq_aK3_m 318, R1dist_to_aa1 632, ns_to_aa1_c 416), and relaunched with the same settings and 61 goals first (R1dist_to_aa1 24, aK2_eq_aK3_m 21, nsmr_to_aa1 10, nslm_to_aa1 3, lra2aa 2, nil3_24 1; R1dist_to_aa1 632 dropped out: its killed final's input was newer than 651's proof). climb.py 4070872, memstage 4070879; rows 72,484 and log line 8,020 on. Evidence: on 5 Dec second finals after their siblings' proofs proved 26 of 456, third ones in unchanged contexts 1 of 157.

**(19 Dec 07:42:39) Paused for the user** ("could we stop all twee runs for a while? I need the machine"): SIGSTOP at 07:41:55-07:42:30 on 30 processes (/project/hintwork/abs/paused-19dec.pids): production loop.py, proofq, XFL, GML, CLS71 climb.py 4070872 and its 8 finals, exp112's climb.py and final, plainlive8, assumetrig, prune2, both memstages, the audit (auditlive.sh, modelcheck -j 3) and crploop.sh. Their parents first, then the children, so no loop started a new run. 0 twee running, 9 paused; my CPU 0.2; the paused processes hold 35.6 GB. Resume: kill -CONT the children before the loops, on the user's word. Wall-clock columns (climb.tsv seconds) will include the pause.

**(19 Dec 07:43:48) Killed for the user's RAM** ("Hm, I do need the RAM"): the paused processes held 35.6 GB with swap full. At 07:43:29 TERM to the 4 wrappers (abs/ul90.sh, gmlive4.sh, xfrlive2k.sh, cls71aa.sh), then TERM and CONT to the 30 paused processes; none left, 0 twee, my RSS 1.2 GB, 60 GB available. Kept running: memwatch, cpuwatch, finalsnap (10 MB each). Every loop's command line, cwd and environment is in /project/hintwork/abs/killed-19dec.txt. Lost: CLS71's 8 first-list finals (about 58 min each: aK2_eq_aK3_m 299 and 323, nslm_to_aa1 1296, R1dist_to_aa1 608, 623, 628, 637, 647), exp112's final, the audit's model check (loops/AUDIT/190728). Restart (on the user's word): production J=4 bash abs/ul90.sh; the side loops by their scripts and commands in killed-19dec.txt; CLS71 by restart119's launch line with the present sets/cls71roundsfirst.re (do not rerun changedfirst.py: the killed finals' inputs are newer than their siblings' proofs, so it would drop them; add R1dist_to_aa1 632), then memstage; exp112 by its command; REPORT's Production now with the new PIDs; prodhistory.
