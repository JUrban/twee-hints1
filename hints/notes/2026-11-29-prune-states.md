# Pruning the saved twee search states (29 Nov)

**Question (the user, 29 Nov):** "there is 1.8T in hintwork/loops - any idea what it is?", then, asked whether the
old states could be needed later, "yes, go ahead".

**What it was.** loops/ was 1,800 GB in 818 dirs; 1,615 GB of it in 554 DIR/states/ dirs: twee's saved search
states (loop.py --dump-state, DIR/states/<goal>.bin, up to about 110 MB each), so that a goal's next run continues
its search (--load-state). Everything else in loops/ came to 185 GB, the largest CLS71 6.7, UL 5.5, CLQ83 4.1 GB.
By group: dirs no live loop uses and not written for more than 7 days 476 dirs, 1,454 GB (53,785 files, of which
52,698 or 1,420 GB for goals production has proved since); written 1-7 days ago 73 dirs, 31 GB; the live loops
129 GB, all loops/UL: solved goals 3,008 files 96 GB, unsolved 512 files 32 GB.

**Can they be needed?** A state is a cache: twee is deterministic, so a run can be redone from scratch. Production
never reads another dir's states. The only state that is the sole record of something is the input of a proof
found by a run that resumed from it, when that proof was not printed (DIR/proofs/<goal>; proofs are printed since
20 Nov 15:03, exp/proofq.py, whose jobs hard-link a loaded state). In loops/UL, of the 3,008 solved goals with a
state, 945 had a printed proof, 2,060 kept outputs had no RESUMETIME line (fresh runs), 3 had load > 0 (reading
the first kept output of each goal).

**What was done.** exp/prunestates.py: every state in dirs that no running process names (/proc cmdline) and whose
states/ was not written for 7 days, and the solved goals' states in loops/UL; kept a state when the dir proved the
goal, the proof was not printed and any kept output of the goal (DIR/r*/out/<goal>, DIR/out/<goal>) loaded a state
(this counts outputs of earlier failed runs too, so it keeps more than the strict minimum). Dry count: 55,418
states to delete (1,320 GB), 1,375 kept (UL 253, UA and UB 178 each, ABc-ABe 139 each, ...), 81 state dirs not
touched (named by a running process, e.g. the --climb-hints dirs, or written in the last 7 days). The deleted
paths and sizes: /project/hintwork/loops/STATES_PRUNED.2026-11-29.tsv; log loops/STATES_PRUNED.log.

**Not done.** Production keeps writing states of goals it then proves; nothing removes a goal's state once it is
solved (loop.py removes it only on some paths, e.g. a chain run).

## The regrowth and cond/PLNL (the user, 29 Nov: "yes, do all three")

* exp/prunestates.py --only-ul: loops/UL alone; dry run while the one-off pass was still in the earlier dirs: 2,755
  states to delete (53 GB), 253 kept.
* exp/prunecond.py: the plain live loop's problem files (cond/PLNL/c<k><S>/p/<goal>.p, about 30 KB each, written every
  cycle for every run) of the rows that are not THM, in every cycle dir except the newest 3 of each sweep letter (the
  next cycle's --prev reads only the previous one; condimport.py copied the THM rows' problems to loops/CI2/p). Dry run:
  367,160 files in 544 cycle dirs, 10.4 GB (sweeps H 181, L 16, N 196, W 163 dirs). A line per dir in cond/PLNL/pruned.tsv.
* abs/prune.sh (exp/prod/side/prune.sh): both every hour, the first an hour after the start. Log loops/PRUNE.log.

## Result and a correction

The one-off pass deleted 55,418 states (1,320 GB; list loops/STATES_PRUNED.2026-11-29.tsv, done 17:32:16) and
prunecond.py 367,160 problem files (10.4 GB; cond/PLNL 12.2 to 1.2 GB, done 17:27:01). Left in loops/UL/states: the 253
kept states of solved goals (43 GB) and 512 of unsolved goals (35 GB).

**Correction.** "3 had load > 0" above is wrong: it read each goal's first kept output, often an earlier round's
failed run. Read in the proving round's output (r<round>/out/<goal>, the round in the goal's first solved.tsv row),
250 of the 253 kept states were loaded by the proving run, whose proof was never printed: they are the only input
those 250 proofs can be reproduced from exactly, so they stay. Printing them first would need each run's exact
command, which runs before 20 Nov did not record.

## Second pass and the widened hourly loop (the user, 29 Nov: "yes, delete them and widen the hourly loop")

Asked why loops/*/states still held a lot: 309 GB were left in 2,897 states. By reason: 1,375 states kept as the input
of a resumed proof with no proof printed in their own dir (230 GB: 1,122 in old dirs, 253 in loops/UL); 509 states
of production's unsolved goals (47 GB); 1,014 in dirs last written 6-7 days before (31 GB). Of the 1,375, 1,350
(228 GB) were of goals with a printed proof in another loop dir (mostly Z6 and P2H); 25 (2.7 GB, 18 goals) had none.

exp/prunestates.py now:
* keeps a state only when no loop dir printed a proof of the goal: a loops/*/proofs/<goal> with "RESULT: Theorem"
  and no "assume_" (CLA67 keeps sketch proofs, with assume_goal_* assumptions, under the bare goal name);
* takes a dir's age from its newest state file (states/'s own mtime was reset by the first pass's deletions, so the
  old dirs looked 0.2 days old).

The pass at 22:27:10 deleted 1,561 states (234 GB: the 1,350 and 211 in dirs now past 7 days); kept 25. Both passes:
56,979 states, 1,555 GB (the rows of loops/STATES_PRUNED.2026-11-29.tsv). abs/prune2.sh (exp/prod/side/prune2.sh,
PID 711756 from 22:28:55) runs prunestates.py over every dir each hour, in place of prune.sh (loops/UL only).

## File sizes, not disk space (asked whether btrfs snapshots kept the deleted files)

The GB figures above are file sizes (ls/du; du on btrfs reports uncompressed size). /project is btrfs with
compress=zstd:2, and the states compress about 5x at zstd level 2 (whole-file zstd -2 on three of loops/UL's states:
ratios 5.0, 5.0, 4.0), so the 1,555 GB deleted took roughly 300 GB on disk. df: 1.9T free (72%) at 17:14, 2.1T (69%)
at 17:32 (0.1 TiB rounding; production kept writing). Snapshots cannot be listed from this sandbox (btrfs subvolume
list: Operation not permitted; no snapper or btrbk config, no snapshot cron job visible). A snapshot holding all of
them would have left df unchanged; one holding part of them cannot be ruled out without root (sudo btrfs subvolume
list -s on the host's mount, sudo compsize on loops/). loops/UL/proofq held no state links.
