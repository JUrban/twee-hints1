# Deep runs without queue renormalisation: an A/B test in production (exp26)

Started 19 Nov 2026, 05:53 UTC, with production ul57 (abs/ul57.sh, hints/exp/portfolio_ul57.sh). Follows
notes/2026-11-19-hint-cost.md (exp25).

## Why

* In a hinted 10 s run, renormalising the queue is 27% of the CPU (the profile). Under `--abstract-time` it is free
  in abstract time, so its 5% budget never binds.
* At 20 s, turning it off left the output byte-identical and saved 16% of the CPU.
* **exp25 (05:29-05:49), 6 walls at 80 s**, exp11's chain commands on production's binary and flags:

| wall | base CPU s, proved | `--queue-cost 0.008` | never (`--cp-renormalise-threshold 1000`) |
|---|---|---|---|
| nil3_23_32_to_28 392 | 20.7, yes | 21.2, yes | 21.6, yes (identical output) |
| aa1_14 482 | 96.1, yes | 106.5, yes | 78.6, **no** |
| mbol_nil3_a 476 | 105.0, yes | 98.5, yes | 83.1, yes |
| KK_Kcom_to_aK1 276 | 134.6, no | 132.6, no | 124.1, no |
| aK2_eq_aK3_c 407 | 177.4, no | 195.7, no | 138.6, no |
| aK2_eq_aK3_q 254 | 289.1, no | 236.0, no | 167.4, no |
| all 6 | **822.8** | 790.5 (−4%) | **613.4 (−25%)** |

* Peak RSS was no higher without renormalisation (e.g. 787 against 949 MB on aK2_eq_aK3_q 254).
* At 80 s the outputs differ: renormalising rescores pairs, so the search order changes. So "never" is a cheaper,
  different search, not a free speedup. Whether it proves as much per run needs volume.

## Design

* loop.py `--ab-args ARGS` (516f416). The deep runs of half the goals get ARGS: runs above the first level's
  budget, so L1, L2, L3 and the 80 s variants, but not p9 and not the 5 s levels. The half is fixed by the parity
  of crc32(goal name), so a goal's resumes stay in its arm. Their results rows carry `ab=1`.
* Arm B: `--cp-renormalise-threshold 1000` (the queue is never renormalised). Arm A: production as before.
* The ratio rule's yields pool both arms, as before. A goal's arm does not decide which level it runs next.
* **The population is production's own deep runs:** near-frontier goals in their current context, about 200 80 s
  runs an hour.

## Measures

* Per level and arm (`levyield.py loops/UL/r5/results.tsv ROW`, L1 against L1/B): runs, proofs, CPU h, proofs per
  CPU hour. The question is whether B's proofs per CPU hour are at least A's. A cost 25% lower with a proof rate
  per run at least 80% of A's would favour B.
* Noise: at about 10% per run and about 100 runs per arm per hour, an arm proves about 10 an hour (±3). An hour
  shows the CPU difference clearly; the proof rates need 2-3 hours to separate by 20%.
* Memory: memwatch kills (>7 GB a run) by arm.

## Results

* 06:02: production went on as ul58, with the cascade 5,40,80,160,320 (40 s chain level; abs/ul58.sh). The A/B goes
  on unchanged, and is measured from ul58's first row (103428): L1 (40 s), L2 (the 40 -> 80 s resume), L3 (160 s)
  and the 80 s variants, each by arm. ul57's 10 minutes (rows 102781-103427) are too few to count.

**07:05, ul58's first hour (rows from 103428):**

| level | arm | runs | proofs | CPU h | per CPU h | CPU s a run |
|---|---|---:|---:|---:|---:|---:|
| L1 (40 s) | A | 114 | 6 | 3.01 | 1.99 | 95 |
| L1 (40 s) | B | 97 | 4 | 2.05 | 1.95 | 76 |

* B costs 20% less a run, as exp25 found at 80 s (25%). Its proofs a run are 4.1% against A's 5.3%. With 10 proofs
  in all, that difference is noise (Fisher p about 0.75).
* No L2 (the 40 -> 80 s resume) or 80 s variant rows yet: after the restart most workers ran 5 s levels.

## 25 Nov 21:21 UTC: production's reading over its last 180,000 results (loops/UL/r5/results.tsv)

Deep runs (budget above 5 s, not p9), arm B = crc32(goal) & 1 (`--cp-renormalise-threshold 1000`), in three
windows of 60,000 results:

| rows | arm | deep runs | proofs | CPU h | per CPU h | proofs a run |
|---|---|---:|---:|---:|---:|---:|
| 183200-243199 | A | 29683 | 344 | 70.8 | 4.86 | 1.16% |
| 183200-243199 | B | 30309 | 363 | 71.8 | 5.06 | 1.20% |
| 243200-303199 | A | 30002 | 60 | 114.9 | 0.52 | 0.20% |
| 243200-303199 | B | 29998 | 78 | 105.3 | 0.74 | 0.26% |
| 303200-363199 | A | 29901 | 211 | 132.2 | 1.60 | 0.71% |
| 303200-363199 | B | 30099 | 207 | 114.3 | 1.81 | 0.69% |
| all | A | 89586 | 615 | 317.8 | 1.93 | 0.69% |
| all | B | 90406 | 648 | 291.4 | 2.22 | 0.72% |

* B is ahead per CPU h in every window; in all, 2.22 against 1.93 (+15%), with 9% less CPU a run and 0.72% against 0.69% proofs a run.
* So on production's hard goals, not renormalising costs no proofs a run and saves CPU; exp53's loss from zero
  (first runs after the first hour, easier goals) does not carry over. My plan to drop the B arm at the next
  restart is withdrawn; the candidate instead is B for all deep runs (one arm then), with this table as the
  baseline to watch.

### Correction (25 Nov 22:05 UTC): the table above did not separate deep runs

results.tsv's `t=` column is the time since the loop started, not the run's budget, so the filter "budget above 5 s"
kept nearly every run. By the level column instead (rows 183944-363943; deep includes variants whose budget may be 5 s,
which get no B args):

| runs | arm | runs | proofs | CPU h | per CPU h | proofs a run | CPU s a run |
|---|---|---:|---:|---:|---:|---:|---:|
| L0 (first runs, the same flags in both arms) | A | 12393 | 310 | 35.5 | 8.72 | 2.50% | 10.3 |
| L0 (first runs, the same flags in both arms) | B | 12546 | 338 | 35.8 | 9.43 | 2.69% | 10.3 |
| deep (every other level and variant) | A | 77208 | 287 | 283.0 | 1.01 | 0.37% | 13.2 |
| deep (every other level and variant) | B | 77853 | 288 | 255.8 | 1.13 | 0.37% | 11.8 |

* Deep runs: B +11% proofs per CPU h. But on the first runs, where both arms run the same flags, B's
  goals give +8% too: the two halves of the goals differ by chance about as much. Adjusted, the arms
  are about even; the evidence for B is weak. The A/B goes on as it is; neither dropped nor extended.

## 15 Dec, after exp114: the window since the correction (rows 363,944-453,655; exp/renormab.py, the same split by the level column)

| runs | arm | runs | proofs | CPU h | per CPU h | proofs a run | s a run |
|---|---|---:|---:|---:|---:|---:|---:|
| L0 | A | 3336 | 118 | 12.9 | 9.14 | 3.54% | 13.9 |
| L0 | B | 3377 | 115 | 13.1 | 8.79 | 3.41% | 13.9 |
| deep | A | 41409 | 351 | 395.3 | 0.89 | 0.85% | 34.4 |
| deep | B | 41022 | 340 | 316.6 | 1.07 | 0.83% | 27.8 |

* Deep runs: the same proofs a run (0.83% against 0.85%), 19% less CPU a run, so 1.07 against 0.89 proofs per CPU h (+20%),
  while on the placebo (L0, the same flags) B's goals are 4% behind. With the 25 Nov window (+11% deep, +8% placebo), never
  renormalising is at least even per run and cheaper. A candidate for all of production's deep runs at its next restart;
  the climber's long finals (17% of their CPU, notes/2026-12-15-queue-renorm-long.md) are tested first (exp115).
