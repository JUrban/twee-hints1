#!/usr/bin/env python3
"""(15 Dec, exp115 context) renormab.py RESULTS.TSV FROM [TO]: production's exp26 A/B (loop.py --ab-args
"--cp-renormalise-threshold 1000": arm B = crc32(goal) & 1, given to runs above the first cascade level, not p9) by the level
column, as the 25 Nov correction in notes/2026-11-19-queue-renorm-ab.md: L0 (both arms the same flags: the placebo) against
deep (every other level and variant). Column 2 THM/NO, column 3 seconds, the level is the field before t=."""
import sys, zlib, collections
p, lo = sys.argv[1], int(sys.argv[2]); hi = int(sys.argv[3]) if len(sys.argv) > 3 else 10 ** 12
n, k, s = collections.Counter(), collections.Counter(), collections.Counter(); first = last = None
for i, l in enumerate(open(p, errors='replace'), 1):
    if i < lo or i > hi:
        continue
    w = l.rstrip('\n').split('\t')
    if len(w) < 4 or w[1] not in ('THM', 'NO'):
        continue
    lev = next((w[j - 1] for j in range(len(w)) if w[j].startswith('t=')), '?')
    if lev == 'p9' or lev.startswith('Vp9'):
        continue
    first = first or i; last = i
    arm = 'B' if zlib.crc32(w[0].encode()) & 1 else 'A'
    grp = 'L0' if lev == 'L0' else 'deep'
    try:
        sec = float(w[2])
    except ValueError:
        continue
    n[grp, arm] += 1; k[grp, arm] += w[1] == 'THM'; s[grp, arm] += sec
print(f'rows {first}-{last} of {p} (p9 levels left out)')
print('| runs | arm | runs | proofs | CPU h | per CPU h | proofs a run | s a run |\n|---|---|---:|---:|---:|---:|---:|---:|')
for g in ('L0', 'deep'):
    for a in ('A', 'B'):
        x = (g, a)
        if n[x]:
            print(f'| {g} | {a} | {n[x]} | {k[x]} | {s[x]/3600:.1f} | {k[x]/(s[x]/3600):.2f} | {100*k[x]/n[x]:.2f}% | {s[x]/n[x]:.1f} |')
