# exp102: the 2,560 s rung on goals near new proofs (11 Dec)

**Question.** The rung's proofs since subset class lemmas came in (7 Dec) cluster next to goals proved shortly before
them: nslm_to_aa1 1395-1407, 1278-1280 and 1266; nsmr_to_aa1 880 with production's 879 and 909 after it; aK2_eq_aK3_gen
681 near 688. Goals that already failed a 2,560 s final with subset class lemmas mostly fail again. Does a list of the
unsolved goals whose near siblings were proved *after* their last subset-era final prove more per final than
ladder2560x (4 in 73)?

**Set.** exp/near102.py (run from /project/hintwork) over sets/all and loops/UL/solved.tsv:
- a goal's last subset-era final is the latest `<goal> NO|THM sketch-runs=...` line of CLS71.log, lines 6679-7005
  (climb.py 1695503 from 7 Dec 05:33:09) and 7006 on (2124412 from 10 Dec 06:30:03), each line's seconds added to its
  climber's start;
- a sibling (same original) counts if loops/UL/hints/<goal> has an mtime from 7 Dec 05:33:09 on and after that final;
- sets/near102.re: the 60 unsolved goals with such a sibling within 10 goal numbers, nearest first (nslm_to_aa1 30, nsmr_to_aa1 24, aK2_eq_aK3_gen 2, R1dist_to_aa1 2, nil3_1K_e 1, nsmr_to_aK1 1),
  then the 3 goals whose ladder2560x finals the restart cut off (nil3_31__goal_573, aK2_eq_aK3_q__goal_278, nil3_31__goal_555);
- sets/near102first.re: the 20 within 3, run first.
Copies in exp/sets/. Goal numbers come from the `__goal_N` names (allowed for scheduling).

**Run.** climb.py 2231725 from 11 Dec 00:33:40 (abs/cls71v.sh, unchanged):
`FIRST=sets/near102first.re RECLIMB=sets/near102.re EXCLUDE=sets/cls71f.excl J=8 FINAL=2560 FINAL_CPU=7200 MORE=1 CHANGED=0 TCLASS=40 TSUB=1 bash abs/cls71v.sh`
CLS71.log line 7089 and climb.tsv row 64,467 on. The ladder2560x climber (2124412) and its 5 running finals were stopped
by PID at 00:33; nil3_24 478 and 480 (about 5,800 s and 5,500 s in) are not listed again.

**Results.**

*Retrospective (11 Dec 04:33, exp/nearretro.py, run from /project/hintwork).* The subset-era rung's 394 finals (CLS71.log line 6679 on; 16 proved by the final itself) by goal-number distance to the nearest sibling solved before the final started (loops/UL/hints mtime; a rewritten hints file looks newer than its proof): ≤1 10/221, ≤3 5/99, ≤10 1/47, ≤30 0/22, ≤998 0/5. To the nearest sibling solved in the 48 h before: ≤1 2/7, ≤3 1/15, ≤10 2/36, ≤30 2/81, ≤998 2/103, none 7/152. Being near a proved sibling matters (nothing proved beyond 10), and a sibling proved within 48 h at distance ≤3 is the best signal seen, on few finals. climb.py's --reclimb-changed K is the live form of this: a goal gets another final when its K nearest proven siblings change.

**Result: 1 of 62** (11 Dec 00:33-16:04): nil3_31 555, one of the 3 finals the 00:33 restart had cut off, listed again at the end: 3,687 s, 41 fill lemmas, 25 same- or subset-axiom class lemmas (aK2_eq_aK3_1243b 17, Ka_eq_aK3 3); its direct rerun failed (4,545 s), a chain credit (16:03, solved 51,411). None of the 20 within 3 of a new proof was proved, nor any within 10: static nearness to recent proofs does not beat the rung's earlier lists (ladder2560x 4 of 73). nsmr_to_aa1 900's final was killed by memwatch at 7.2 GB (5,021 s). 358 of the 374 unsolved goals have had a 2,560 s final with subset class lemmas; the rung goes up to 10,240 s ([notes](2026-12-11-rung-10240.md)).
