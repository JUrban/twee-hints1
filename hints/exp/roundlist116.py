#!/usr/bin/env python3
"""(16 Dec) CLS71's round list for abs/cls71aa.sh's --reclimb-rounds (run from /project/hintwork).

  roundlist116.py OUT.re FIRST.re
OUT.re: every unsolved goal of sets/all outside sets/cls71f.excl, in sets/all's order (climb.py orders by FIRST, finals so far,
distance to the nearest solved sibling). FIRST.re: sets/xfer115.re's unsolved goals with no CLS71 final from climb.tsv row
68,372 (exp115's first row) on: the young finals a restart killed and any never started. Both written atomically.
"""
import os, sys
out, first = sys.argv[1], sys.argv[2]
assert out.endswith('.re') and first.endswith('.re') and out != first
S = {l.split('\t')[0] for l in open('loops/UL/solved.tsv')}
ex = set(open('sets/cls71f.excl').read().split())
allg = open('sets/all').read().split()
U = [g for g in allg if g not in S and g not in ex]
had = {w[0] for w in (l.split('\t', 3) for l in open('loops/CLS71/climb.tsv').readlines()[68371:]) if len(w) > 1 and w[1] == 'final'}
F = [g for g in open('sets/xfer115.re').read().split() if g not in S and g not in ex and g not in had]
for p, gs in ((out, U), (first, F)):
    with open(p + '.new', 'w') as f:
        f.writelines(g + '\n' for g in gs)
    os.replace(p + '.new', p)
print(f'{out}: {len(U)} unsolved goals outside sets/cls71f.excl; {first}: {len(F)} of sets/xfer115.re without a final since row 68,372')
