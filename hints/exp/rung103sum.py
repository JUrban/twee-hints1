#!/usr/bin/env python3
"""exp103's result paragraph from climb.tsv rows (12 Dec): the 10,240 s rung's finals from row FROM on.

  rung103sum.py CLIMB.TSV FROM HEAPFIX_ROW STAMP [KILLED_GOALS]   # a markdown paragraph for notes/2026-12-11-rung-10240.md
KILLED_GOALS: comma list of goals whose last final I killed (their rows' times are printed)
"""
import sys, collections

path, first, fix, stamp = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
killed = sys.argv[5].split(',') if len(sys.argv) > 5 else []
rows = []
for i, l in enumerate(open(path), 1):
    w = l.rstrip('\n').split('\t')
    if i >= first and len(w) > 5 and w[1] in ('final', 'listen', 'direct'):
        rows.append((i, w[0], w[1], w[3], float(w[5])))
fin = [r for r in rows if r[2] == 'final']
after = [r for r in fin if r[0] >= fix]
thm = [r for r in rows if r[3] == 'THM']
cpu = sum(r[4] for r in fin)
cap = [r for r in after if r[4] >= 28800]
orig = collections.Counter(r[1].split('__goal_')[0] for r in after)
goals = collections.Counter(r[1] for r in after)
print(f"**{stamp}: stopped, {len(thm)} proved.** {len(fin)} finals from climb.tsv row {first} on "
      f"({len(fin) - len(after)} before the heap fix at row {fix}, ended on the 6 GB heap), {cpu / 3600:.1f} CPU hours, "
      f"no listened or direct proof. Of the {len(after)} finals with the 12 GB heap, {len(cap)} ran to the 28,800 s CPU "
      f"cap (twee checks it between main-loop steps: up to {max(r[4] for r in after) - 28800:.0f} s past it) and "
      f"{len(after) - len(cap)} ended earlier ({min(r[4] for r in after):.0f}-"
      f"{max((r[4] for r in after if r[4] < 28800), default=0):.0f} s). By original: "
      + ', '.join(f'{o} {n}' for o, n in orig.most_common()) + f"; {len(goals)} goals"
      + (f" ({', '.join(g.split('__goal_')[1] + ' x' + str(n) for g, n in goals.items() if n > 1)} twice)" if any(n > 1 for n in goals.values()) else '')
      + (". Killed by me: " + ', '.join(f"{g.split('__goal_')[0]} {g.split('__goal_')[1]} at {[r[4] for r in after if r[1] == g][-1]:.0f} s" for g in killed) if killed else '')
      + ". Each final cost about 4x a 2,560 s final (which the 7,200 s cap ends), and the 2,560 s rung with subset class "
      f"lemmas proved 17 of 443 (3.8%). At that rate {len(after)} finals would give {len(after) * 17 / 443:.1f} proofs, so 0 is no proof that the longer rung "
      "is worse per final; per CPU hour it is at best a quarter as good. The rung stops here; the "
      "remaining goals of sets/rung10k103.re get no 10,240 s final.")
