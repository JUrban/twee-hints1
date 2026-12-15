#!/usr/bin/env python3
"""(14 Dec; notes/2026-12-14-z9-tail.md) z9tsrc.py: where Z9T's new goals come from (run from /project/hintwork).

New goals = sets/all goals in loops/Z9T/solved.tsv and not in loops/Z9/solved.tsv (Z9 at its 8 h copy). Each one is credited to
the first THM row the loop wrote after the copy (loops/Z9T/r1/results.tsv from row 56,458: level L0, L1+ or V* variants), else
to the climber (loops/Z9T_CL/climb.tsv: a final/direct/chain THM row, else a listen THM row), else to the side loops (the
transfer and derived-rule loops' goals reach solved.tsv by sync, with no results row). Also prints the climber's finals and
proved finals, and whether any of Z9T's goals is one production (loops/UL/solved.tsv) lacks."""
import collections
z9 = {l.split('\t')[0] for l in open('loops/Z9/solved.tsv')}
zt = {l.split('\t')[0] for l in open('loops/Z9T/solved.tsv')}
a = set(open('sets/all').read().split())
u = {l.split('\t')[0] for l in open('loops/UL/solved.tsv')}
new = (zt & a) - z9
rows = [l.rstrip('\n').split('\t') for l in open('loops/Z9T/r1/results.tsv')][56457:]
lv = {}
for w in rows:
    if len(w) > 4 and w[1] == 'THM' and w[0] in new and w[0] not in lv:
        lv[w[0]] = w[4]
cl = [l.rstrip('\n').split('\t') for l in open('loops/Z9T_CL/climb.tsv')]
cf = {w[0] for w in cl if len(w) > 3 and w[1] in ('final', 'direct', 'chain') and w[3] == 'THM'} & new
ls = {w[0] for w in cl if len(w) > 3 and w[1] == 'listen' and w[3] == 'THM'} & new
nf = sum(1 for w in cl if len(w) > 3 and w[1] == 'final'); tf = sum(1 for w in cl if len(w) > 3 and w[1] == 'final' and w[3] == 'THM')
c = collections.Counter()
for g in new:
    if g in lv:
        l = lv[g]; c['loop ' + ('L0' if l == 'L0' else 'L1+' if l.startswith('L') else 'variants' if l.startswith('V') else l)] += 1
    elif g in cf: c['climber final'] += 1
    elif g in ls: c['climber listening'] += 1
    else: c['transfer or derived-rule (synced)'] += 1
print(f'new goals since Z9: {len(new)}; Z9T solved {len(zt & a)}, not in production {len((zt & a) - u)}')
print('; '.join(f'{k} {v}' for k, v in c.most_common()))
print(f'climber finals {nf}, proved {tf}; loop runs since the copy {len(rows)}')
