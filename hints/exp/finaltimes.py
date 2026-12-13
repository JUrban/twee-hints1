#!/usr/bin/env python3
"""(13 Dec, exp107) finaltimes.py CLIMB.TSV FROM [SKIP_FROM-SKIP_TO ...]: when the climber's finals prove their goals.

From row FROM on (skipping the row ranges given, e.g. exp103's 10,240 s rung 65297-65453): the final rows (column 2
'final'), how many proved (column 4 THM), the proved ones' times (column 6: elapsed seconds, so including any SIGSTOP pause;
CPU time is at most this) in bins, and how many finals ran past each candidate cap. A final that fails runs to its CPU cap or
its abstract-time budget, so a lower cap saves on nearly every final; it loses the proofs found after it."""
import sys

path, start = sys.argv[1], int(sys.argv[2])
skip = [tuple(map(int, r.split('-'))) for r in sys.argv[3:]]
n, thm, times, over = 0, 0, [], {3600: 0, 5200: 0, 6000: 0}
for i, l in enumerate(open(path), 1):
    if i < start or any(a <= i <= b for a, b in skip):
        continue
    w = l.rstrip('\n').split('\t')
    if len(w) < 6 or w[1] != 'final':
        continue
    n += 1
    t = float(w[5] or 0)
    for c in over:
        over[c] += t > c
    if w[3] == 'THM':
        thm += 1
        times.append(t)
times.sort()
bins = [(0, 640), (640, 1280), (1280, 2560), (2560, 3600), (3600, 5000), (5000, 10 ** 9)]
print(f'rows {start}+ (skipping {skip}): {n} finals, {thm} proved')
print('proved by time: ' + ', '.join(f'{a}-{b if b < 10 ** 9 else "inf"} s: {sum(a < t <= b for t in times)}' for a, b in bins))
print('proof times: ' + ' '.join(f'{t:.0f}' for t in times))
print('finals past each cap: ' + ', '.join(f'{c} s: {k}' for c, k in over.items()))
for c in over:
    kept = sum(t <= c for t in times)
    print(f'cap {c} s: keeps {kept} of {thm} proofs')
