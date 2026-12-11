# exp98: re-climb only when the context changed (5 Dec)

**Question.** The climber's 640 s pool finals on the unsolved goals: round one (ladder640e) 4 of 152, round two
(ladder640f) 26 of 456, round three (ladder640g) 1 of 157 when stopped. Does a final pay only when its context (the
lemma axioms it is given) changed since the goal's last final?

**Evidence (5 Dec 14:43).** Of the 156 goals of round three with a final, 151 had no proof in their original since
their previous final (last run: max mtime of loops/CLS71/tmp/<goal>.* without .w.p; a proof's time: mtime of
loops/UL/hints/<goal>); round two came after the com_Ralt proofs and nslm_to_aa1 1393 and 1422, and 20 of its 26
proofs were com_Ralt goals, each proof giving its neighbours a new lemma. Of the 240 goals still waiting, 120 had a
new proof in their original since their last final (115 nslm_to_aa1), 27 within 10 proof lines.

**Method.** climb.py `--reclimb-changed K` (commit cc55517): a goal of the --reclimb list that already had a final
gets another only when the set of its K nearest proven siblings (by proof line, as climb.py and loop.py choose sibling
lemma axioms) differs from the set at its last final. For a final in this run, the set at the final's start; for an
earlier final, the siblings proved before the goal's last run (the mtimes above; a rewritten hints file can make an
old proof look new, which only costs an extra final). With `--reclimb-more 0` there is no per-run cap: a goal comes
back whenever its context changes, Veroff's loop at the level of single goals. The 4th and later finals of a goal still
count toward --reclimb-max 99. Arms of the pool A/B (exp97) unchanged.

**Run.** abs/cls71s.sh (cls71r.sh plus `--reclimb-more "${MORE:-0}" --reclimb-changed "${CHANGED:-30}"`),
`RECLIMB=sets/ladder640g.re EXCLUDE=sets/cls71f.excl J=10`: climb.py 1451037 from 5 Dec 14:46:55, log line 6207,
climb.tsv row 56,469 on. Eligible at the start (the same rule offline): 83 of the 396 unsolved goals of the list, 73
of them nslm_to_aa1. The 10 running round-three finals were killed (no orphans). When no goal is eligible the
climber idles until a proof changes some goal's context; the health check's idle test then says so.

**Measure.** Proofs per final and per final-hour against round three's 1 of 157 (same 640 s finals, same J);
proofs in originals other than nslm_to_aa1.

**Result (stopped 5 Dec 18:33:04).** 56 finals under the rule (climb.tsv rows 56,469-57,244), 0 proved; with round
three's 1 of 157, the 640 s finals on these goals are spent, changed context or not (the nslm_to_aa1 contexts gained
only the two proofs of 2 Dec). The rule stays in climb.py (off by default) for when new proofs arrive in bulk.

**Next: the 2,560 s rung for every unsolved goal.** sets/ladder2560r.re: the 396 unsolved goals of ladder640g. abs/cls71s.sh
with `RECLIMB=sets/ladder2560r.re EXCLUDE=sets/cls71f.excl J=8 FINAL=2560 FINAL_CPU=7200 MORE=1 CHANGED=0`: one
2,560 abstract s final each (CPU cap 7,200 s), the pool A/B arms unchanged. CLS71's earlier 2,560 s rung (27-29 Nov,
before the pool) proved 11 of 115 goals that had failed at 640 s; abs/memwatch.py killed only 1-2 runs a day then, so
such finals mostly stay under its 7 GB. J=8 for its 45 GB total. climb.py 1477229 from 5 Dec 18:33:07, log line 6271,
climb.tsv row 57,245 on (10 running finals killed, no orphans).

## The 2,560 s rung's first day; fill lemmas in listened proofs (6 Dec 04:38)

**Rung.** From climb.tsv row 57,245: 42 finals by 04:36, 1 proved, R1dist_to_aa1 609 (the watcher's alert; earlier the
same rung on 27-29 Nov proved 11 of 115). Meanwhile the XFL transfer loop proved aK2_eq_aK3_gen 683 (04:16; production
then ran 50 runs and went idle again).

**Listened proofs refused for fill lemmas.** CLS71.log has 64 "not credited" listen lines; the goals they proved were
all solved some other way later except two, nil3_26__goal_518 (proved 9 times) and aK2_eq_aK3_l__goal_560 (6 times),
in the finals of nil3_31 555, 566, 573 and nil3_24 477. Every refusal named only true_N premises: the run's fill lemmas,
which loop.py's listen_bad_premises refused for a goal of another original. Listening across originals pairs only
originals with the same axiom lines (lemmas.axiom_key; the same for nil3_31, nil3_26, aK2_eq_aK3_l and nil3_24), and a
fill lemma is a theorem of its original's axioms (proved from them and recorded premises in fillprem.tsv), so such a
proof is a proof of the listened goal. Fixed in loop.py and exp/trust.py (commit 223e2e0): listen_bad_premises lets
true_N through in the cross-original branch (still refusing a bare lemma_knn_N and the target's hypotheses: tested on
the nil3_26 518 case), and trust.py takes a used.tsv row tagged listen:T to name T's original's fill lemmas
(FILL:<dir>:<orig(T)>:true_N). Production's loop.py (ul90, running) and the live climbers load the code at their next
start.

**Restart.** abs/cls71t.sh (cls71s plus `${FIRST:+--reclimb-first "$FIRST"}`) with FIRST=sets/listenfirst.re (nil3_31
555 and 573, whose finals listened both goals; 566 and nil3_24 477 are solved), RECLIMB=sets/ladder2560s.re (354: the
2 first, then ladder2560r's unsolved goals without a 2,560 s final since row 57,245, so the restart's reset of
--reclimb-more gives none a second one), J=8, FINAL=2560, FINAL_CPU=7200, MORE=1, CHANGED=0: climb.py 1542684 from
6 Dec 04:38:22, log line 6325, climb.tsv row 57,632 on (8 running finals killed, no orphans).

**6 Dec 06:14-06:47.** memwatch killed 4 of production's runs (R1dist_to_aa1 567, 532, 523, 606; all twee over 45 GB)
while CLS71's 8 2,560 s finals held 4-5 GB each. nil3_31 555's final (7,252 s) proved nothing and listened nothing this
time; 573's ended likewise. Restart at J=6: sets/ladder2560t.re (346: ladder2560s without the goals with a 2,560 s
final, 47 by then, or running for more than an hour), climb.py 1556663 from 06:47:09. Stopped at 06:58 for exp99
([class fills](2026-12-06-class-fills.md)); the rung resumes from ladder2560t.re afterwards.

**6 Dec 13:47.** The rung resumed after exp99 ([class fills](2026-12-06-class-fills.md): 3 of 113, all with class
lemmas) with them on: abs/cls71u.sh, RECLIMB=sets/ladder2560u.re (346: ladder2560s's unsolved goals without a
2,560 s final in climb.tsv rows 57,245-57,770, 48 had one; nsmr_to_aa1 922, killed at 06:47, is back), J=8,
FINAL=2560, FINAL_CPU=7200, MORE=1, CHANGED=0, TCLASS=40: climb.py 1601180 from 13:47:28, log line 6479 and climb.tsv
row 58,993 on.

**6 Dec 21:18.** The rung since 13:47 (climb.py 1601180): 0 of 28 finals with class lemmas on (all its goals so far
nslm_to_aa1, R1dist_to_aa1 and others without same-axiom originals). Counting the rung from 5 Dec 18:33: 1 of 76.
Stopped for exp100 ([120 class lemmas](2026-12-06-class-fills-120.md)) with 8 finals running (R1dist_to_aa1 676
after 2 h 40 min: twee's --max-cpu 7200 is not exact; finals of this rung ran 8,392 to 9,375 s). Resumes from
sets/ladder2560v.re (316).

**6 Dec 22:52 - 7 Dec 07:40.** The rung resumed from sets/ladder2560v.re (climb.py 1654251 from 22:52:36, TCLASS=40), was stopped at 23:04 for exp101 ([subset fills](2026-12-06-subset-fills.md), 0 of 108) with no final done, and resumed at 05:33:09 with subset class lemmas on as well (abs/cls71v.sh, TSUB=1, climb.py 1695503, climb.tsv row 60,858 on). R1dist_to_aa1 579 proved by its final at 06:54 (4,607 s wall, 48 of its own fill lemmas, no class lemmas: no original with a subset of its axioms has fills), and its direct rerun without fill lemmas proved it too (2,787 s), credited 07:40 (loops/UL/solved.tsv, solved 51,385). Counting the rung from 5 Dec 18:33: 2 proved, both R1dist_to_aa1 (609, 579).

**7 Dec 15:00.** nslm_to_aa1 1395 proved by its final (5,164 s wall) with 72 fill lemmas: 39 of its own and 33 class lemmas from originals with a proper subset of its axioms (aK2_eq_aK3_1243b 22, Ka_eq_aK3 7, aK2rev 2, aKperms_1 1, aK1_eq_aK3 1; climb.py --true-class-subset, exp101's option). Its direct rerun without them failed (5,444 s), so it is a chain proof: credited 16:30 (loops/UL/solved.tsv, solved 51,386), the fill lemmas written as hints. The first credit resting on subset class lemmas. Trust: the --exposed rule trusts proofs outside the 43 exposed originals because every lemma comes from a theory within the target's; checked that the exposed list is closed under axiom supersets (no unexposed original's axioms include an exposed one's) and that the five source originals are proper subsets of nslm_to_aa1 and unexposed. Counting the rung from 5 Dec 18:33: 3 proved (R1dist_to_aa1 609, 579; nslm_to_aa1 1395): 76 finals to 6 Dec 21:18 and 44 since 7 Dec 05:33 (climb.tsv rows 60,858 on, at 16:31). Trust run loops/TRUSTNOW/t1631 (--exposed): 51,386 solved, 0 untrusted.

**7 Dec 17:29.** nslm_to_aa1 1397 proved by its final (3,342 s wall) with 42 fill lemmas: 23 of its own and 19 subset class lemmas (aK2_eq_aK3_1243b 13, Ka_eq_aK3 5, aKperms_1 1), and 1395's proof among its lemmas. The direct rerun without fill lemmas, with that proof's hints, proved it in 200 s: credited 17:33 as a direct proof (solved 51,387). The class lemmas found the first proof; its hints carry the rest.

**7 Dec 17:36-19:48.** Production's cascade from 1395 and 1397 proved nslm_to_aa1 1402, 1396 (also a rung final at the time) and 1401. The rung: nsmr_to_aa1 923 proved by its final at 18:43 (4,174 s wall; 54 fill lemmas, 20 of them subset class lemmas: aK2_eq_aK3_1243b 16, nsmr_to_aK1 2, Ka_eq_aK3 2; its direct rerun without them failed after 7,181 s, so a chain proof resting on them, credited 20:42, solved 51,392); nslm_to_aa1 1407 by its final in 54 s (36 fill lemmas, 22 subset class lemmas), its direct rerun in 138 s, credited 19:48 (solved 51,391). Of the rung's 5 proofs since 05:33, 4 used subset class lemmas.

**8 Dec 03:43.** nslm_to_aa1 1278 listened in the 2,560 s final of nslm_to_aa1 1311 (its proof reprinted in a 3,981 s rerun; 35 own fill lemmas and 25 subset class lemmas: aK2_eq_aK3_1243b 19, Ka_eq_aK3 6), credited 03:43 (solved 51,393). Of the rung's 6 proofs since 7 Dec 05:33 (90 finals), 5 used subset class lemmas.

**8 Dec 17:12.** nslm_to_aa1 1174 proved by its final (1,682 s wall; 60 fill lemmas, 32 of them subset class lemmas: aK2_eq_aK3_1243b 21, Ka_eq_aK3 7, aK2rev 2, aKperms_1 1, aK1_eq_aK3 1); its direct rerun without them proved it too (1,279 s), credited 17:34 (solved 51,394). Of the rung's 7 proofs since 7 Dec 05:33 (149 finals), 6 used subset class lemmas.

**9 Dec 00:17.** nslm_to_aa1 1279 (1278's neighbour) proved by its final (3,814 s wall; 53 fill lemmas, 24 subset class lemmas: aK2_eq_aK3_1243b 17, Ka_eq_aK3 6, aKperms_1 1); its direct rerun failed (5,633 s), a chain proof credited 01:50 (solved 51,395). Trust run loops/TRUSTNOW/t0138 (started 01:38, before that credit): 51,394 solved, 0 untrusted. Of the rung's 8 proofs since 7 Dec 05:33 (180 finals), 7 used subset class lemmas.

**9 Dec 10:34.** aK2_eq_aK3_d 618, the rung's first proof outside nslm_to_aa1/nsmr_to_aa1: final 1,357 s wall, 47 fill lemmas, 24 subset class lemmas (aK2_eq_aK3_1243b 19, Ka_eq_aK3 4, aKperms_1 1); its direct rerun proved it without them (219 s), so a direct credit (10:37, solved 51,396). Of the rung's 9 proofs since 7 Dec 05:33 (222 finals), 8 used subset class lemmas.

**9 Dec 19:02.** nsmr_to_aK1 640 proved by listening (--listen-class: nsmr_to_aK1 has nsmr_to_aa1's axioms) in the final of nsmr_to_aa1 906, which itself failed (8,159 s wall); 640's rerun printed its proof (1,865 s); credited 19:02 (solved 51,397). Its proof used 4 fill lemmas, 2 of them subset class lemmas (Ka_eq_aK3, aK2_eq_aK3_1243b) and 1 a same-axiom class lemma of nsmr_to_aK1. Of the rung's 10 proofs since 7 Dec 05:33 (261 finals), 9 used subset class lemmas. The list (sets/ladder2560v.re) had 62 goals without a final at 17:00; the next one, sets/ladder2560w.re (84), holds the unsolved goals of sets/all outside it with no final since 7 Dec 05:33 (they had a 2,560 s final before, without subset class lemmas): nslm_to_aa1 37, R1dist_to_aa1 20, nsmr_to_aa1 10, 17 more.

**10 Dec 00:09.** nsmr_to_aa1 914 proved by listening in the final of nsmr_to_aa1 896 (which failed, 8,061 s wall); 914's rerun printed its proof (4,786 s); credited (solved 51,398). Its proof used 5 fill lemmas and 18 subset or same-axiom class lemmas (aK2_eq_aK3_1243b 12, Ka_eq_aK3 4, nsmr_to_aK1 1, aK2rev 1). Of the rung's 11 proofs since 7 Dec 05:33 (279 finals), 10 used subset class lemmas.

**10 Dec 00:35.** nslm_to_aa1 1400 (between production's 1396 and 1401) proved by listening in the final of nslm_to_aa1 1269; its rerun printed its proof (1,611 s); credited (solved 51,399). Its proof used 22 fill lemmas and 24 subset class lemmas (aK2_eq_aK3_1243b 16, Ka_eq_aK3 5, aK1_eq_aK3 2, aK2rev 1). Of the rung's 12 proofs since 7 Dec 05:33 (282 finals), 11 used subset class lemmas.

**10 Dec 01:02.** Production's cascade proved nslm_to_aa1 1345 (solved 51,400).

**10 Dec 02:26.** aK2_eq_aK3_gen 688 proved by its final (1,370 s wall; 18 fill lemmas used: 7 same-class, 11 subset class lemmas: aK2_eq_aK3_1243b 7, nil3_15to7 3, Ka_eq_aK3 1); its direct rerun proved it without them in 10 s, so a direct credit (solved 51,401). Of the rung's 13 proofs since 7 Dec 05:33 (291 finals), 12 used subset class lemmas.

**10 Dec 04:13-04:45.** The rung's first nil3 proofs, two minutes apart, both by their finals with subset class lemmas and both direct credits: nil3_29 510 (final 2,791 s wall; 49 fill lemmas, 26 subset class lemmas: aK2_eq_aK3_1243b 18, Ka_eq_aK3 2, nil3_24/26/27/30 6; direct rerun 185 s; solved 51,402) and nil3_1K_e 539 (final 3,964 s; 37 fill lemmas, 21 subset class lemmas: aK2_eq_aK3_1243b 16, Ka_eq_aK3 4, aK2_eq_aK3_j 1; direct rerun 1,738 s; solved 51,403). Of the rung's 15 proofs since 7 Dec 05:33 (301 finals), 14 used subset class lemmas.

**10 Dec 05:16.** Ka_eq_aK3 496 (an original whose fill lemmas other rung proofs used) proved by its final (3,529 s wall; 47 fill lemmas, 21 subset class lemmas: aK2_eq_aK3_1243b 20, aKperms_1 1); its direct rerun proved it without them in 68 s, a direct credit (solved 51,404). Of the rung's 16 proofs since 7 Dec 05:33 (303 finals), 15 used subset class lemmas.

**10 Dec 06:30.** sets/ladder2560v.re ran out at about 06:00 (its last 7 goals all running); with 5 left, climb.py 1695503 and its 5 finals were stopped at 06:29 (the 2 oldest, aK2_eq_aK3_gen 695 and nil3_23_32_to_31 603 at about 6,000 s, not listed again; nil3_24 478 and 480 and aK2_eq_aK3_q 278 listed again). Totals from 7 Dec 05:33 (climb.tsv rows 60,858-63,778): 16 proved in 308 finals (12 finals, 4 by listening), 15 with subset class lemmas. The rung resumed at 06:30:03 as climb.py 2124412 (same settings) on sets/ladder2560x.re (87: ladder2560w's 84, none solved meanwhile, and those 3), log line 7006 and climb.tsv row 63,779 on.

**10 Dec 17:53.** ladder2560x's first proof, in its 45th final: nslm_to_aa1 1280, the neighbour of 1278 and 1279 (proved 8 and 9 Dec, after 1280's two earlier finals): final 541 s wall, 58 fill lemmas, 23 subset class lemmas (aK2_eq_aK3_1243b 17, Ka_eq_aK3 6); its direct rerun proved it without them (783 s), a direct credit (18:06, solved 51,405). Its 44 finals before it proved nothing: goals that failed a 2,560 s final before subset class lemmas mostly fail again with them; the one proof is next to new proofs, as the 1395-1407 and 1278-1279 clusters.

**10 Dec 19:25.** nslm_to_aa1 1266 (near the 1278-1280 cluster), ladder2560x's 52nd final: 4,516 s wall, 68 fill lemmas, 33 subset class lemmas (aK2_eq_aK3_1243b 21, Ka_eq_aK3 8, aK1_eq_aK3 2, aKperms_1 1, aK2rev 1); its direct rerun proved it without them (3,109 s), a direct credit (20:17, solved 51,406).

**10 Dec 21:22.** nsmr_to_aa1 880, ladder2560x's 60th final: 3,523 s wall, 61 fill lemmas, 30 subset or same-axiom class lemmas (aK2_eq_aK3_1243b 20, Ka_eq_aK3 5, nsmr_to_aK1 4, aK2rev 1); its direct rerun proved it without them (1,316 s), a direct credit (21:44, solved 51,407). ladder2560x: 3 proofs in 60 finals.

**10 Dec 21:47 and 22:26.** Production's cascade proved nsmr_to_aa1 879 and 909 after 880's hints came in.

**10 Dec 23:23.** aK2_eq_aK3_gen 681 (near 688, proved 10 Dec 02:26), ladder2560x's 68th final: 3,745 s wall, 32 fill lemmas, 18 subset class lemmas (aK2_eq_aK3_1243b 11, Ka_eq_aK3 4, nil3_15to7 3); its direct rerun failed (4,163 s), a chain credit (solved 51,410).

**11 Dec 00:33.** ladder2560x stopped with 4 proofs in 73 finals and 5 finals running (nil3_24 478 and 480 at about 5,800 s and 5,500 s, not listed again; nil3_31 573 and 555 and aK2_eq_aK3_q 278 listed again). The rung goes on as exp102 on goals near new proofs ([notes](2026-12-11-near-new-proofs.md), climb.py 2231725).

**11 Dec 14:48.** nil3_31 555, exp102's 60th final (listed again after the 00:33 cut-off): 3,687 s, 41 fill lemmas, 25 same- or subset-axiom class lemmas (aK2_eq_aK3_1243b 17, Ka_eq_aK3 3, nil3_30, nil3_26, nil3_24, aK2rev, aK2_eq_aK3_l 1 each); its direct rerun failed (4,545 s), a chain credit (16:03, solved 51,411). exp102 ended 1 of 62; the rung goes up to 10,240 s as exp103 ([notes](2026-12-11-rung-10240.md), climb.py 2321106 from 16:04:44).
