# exp111: GHC's non-moving collector for twee's memory peaks (15 Dec, launched 15:07:59)

## Question
Twee's memory totals swing by about 9 GB within seconds (34.7 GB at 10:52, 42.8 GB at 10:53:19, 33.5 GB just after, on 15 Dec)
and memwatch's 45 GB limit killed a 4,487 s CLS71 final at 10:49:33 and two Z9T runs at 14:53 and 15:04
([2026-12-13-final-cap.md](2026-12-13-final-cap.md)). -F1.25 (exp107c) brought a copying collection's peak to 1.88x the live data;
GHC's non-moving collector (-xn, GHC 9.4.7 here, the non-threaded RTS: it marks and sweeps the oldest generation in place, without
a second copy) should peak near the live data plus fragmentation. If it does at about the same CPU per unit of search, more
finals fit under the 45 GB and the spikes that kill runs go.

## Set and commands
exp107b/c's final: ~/.config/fc1dev/scratch/gc107b/cmd (twee-e61v on nslm_to_aa1 1335 with its hints, --abstract-time 2000,
--max-cpu 2400, --print-given), two runs side by side at nice 5 (exp/gc111_run.sh, out ~/.config/fc1dev/scratch/gc111):
* D' GHCRTS="-M12g -F1.25 -s..." (the wrapper's setting; exp107c's D, rerun now as the same-time control)
* E  GHCRTS="-M12g -xn -s..."
Compared: peak RSS (time -v), max residency, MUT and GC seconds, considered critical pairs per CPU second, given sequences (a
prefix of each other if only memory and speed change). A 5 s check run accepted -xn (GHC -s lists Gen 1 syncs and concurrent).

## Aside: a latent result bug found on the way
configIsComplete (src/Twee.hs:465) checks cfg_max_time but not cfg_max_cpu, so a run with --max-cpu and no --max-time that hits
the CPU cap and has no other incompleteness reports CounterSatisfiable (the 5 s check run did). Every production and climber run
passes --max-time, so they report GaveUp, and no hints/*.py reads CounterSatisfiable: harmless now; fix (add cfg_max_cpu == 0)
at the next twee build.

## Launch
exp/gc111_run.sh started both at 15:08 (E = PID 3390088, -xn; D' = PID 3390089, -F1.25, checked in /proc/PID/environ); a sampler
writes epoch, E's RSS KB and CPU, D''s RSS KB and CPU every 10 s to gc111/rss.tsv. Expected end about 15:50 (2,400 s CPU at
nice 5 on a loaded machine).
