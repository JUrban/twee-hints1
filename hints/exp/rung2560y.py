#!/usr/bin/env python3
"""exp106 (12 Dec): the climber's 2,560 s rung again, one more final for every unsolved goal (run from /project/hintwork).

  rung2560y.py OUT.re FIRST.re [SUBSET_FROM SUBSET_TO]
OUT.re: the unsolved goals of sets/all (not in loops/UL/solved.tsv), one goal name a line, as climb.py --reclimb reads.
FIRST.re: those with no CLS71 final in climb.tsv rows SUBSET_FROM..SUBSET_TO (the 2,560 s rung with subset class
lemmas, 60858-65236) and none from row 65252 on (exp103's 10,240 s rung). Goal names only; no other data.
"""
import sys

out, first = sys.argv[1], sys.argv[2]
lo, hi = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (60858, 65236)
solved = {l.split('\t')[0] for l in open('loops/UL/solved.tsv')}
uns = [g for g in open('sets/all').read().split() if g not in solved]
had = set()
for i, l in enumerate(open('loops/CLS71/climb.tsv'), 1):
    w = l.split('\t', 3)
    if len(w) > 2 and w[1] == 'final' and (lo <= i <= hi or i >= 65252):
        had.add(w[0])
new = [g for g in uns if g not in had]
with open(out, 'w') as f:
    f.writelines(f'{g}\n' for g in uns)
with open(first, 'w') as f:
    f.writelines(f'{g}\n' for g in new)
print(f'{len(uns)} unsolved goals -> {out}; {len(new)} without a subset-era 2,560 s or a 10,240 s final -> {first}')
