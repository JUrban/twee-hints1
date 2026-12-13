#!/usr/bin/env python3
"""exp105b (13 Dec): the climber's list when it restarts with --xfer (run from /project/hintwork).

  xferlist105.py LIST.re FROM_ROW XFER_ORIGINAL OUT.re
OUT.re: the goals of LIST.re (exp106: sets/rung2560y106.re) that are unsolved and had no CLS71 final from climb.tsv row
FROM_ROW on (exp106's first row, 65454), and the unsolved goals of XFER_ORIGINAL that had one (they get another, now with
their re-proved lemmas; climb.py runs goals with fewer finals first, so these come after the others).
"""
import sys
lst, row, xo, out = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
assert out.endswith('.re') and out != lst
solved = {l.split('\t')[0] for l in open('loops/UL/solved.tsv')}
had = set()
for i, l in enumerate(open('loops/CLS71/climb.tsv'), 1):
    w = l.split('\t', 3)
    if i >= row and len(w) > 2 and w[1] == 'final':
        had.add(w[0])
goals = [g.strip() for g in open(lst) if g.strip()]
rest = [g for g in goals if g not in solved and g not in had]
again = [g for g in goals if g not in solved and g in had and g.startswith(xo + '__goal_')]
with open(out, 'w') as f:
    f.writelines(g + '\n' for g in rest + again)
print(f'{len(rest)} goals without an exp106 final, {len(again)} {xo} goals again -> {out} ({len(rest) + len(again)})')
