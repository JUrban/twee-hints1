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
