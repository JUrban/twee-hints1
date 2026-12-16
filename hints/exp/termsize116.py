#!/usr/bin/env python3
"""exp116 (16 Dec, notes/2026-12-16-term-size.md): how big are the terms of real proofs? For --max-term-size, which drops a
critical pair at dequeue when a side's KBO size (function symbols and variables, each weight 1) is over N.
Usage: termsize116.py HINTSDIR [N ...]  (each file: one proof step a line, its two sides tab-separated, as loops/UL/hints).
Prints the largest sides, quantiles, and for each N the steps and files (goals) with a side over N."""
import collections, os, re, sys
d = sys.argv[1]; Ns = [int(x) for x in sys.argv[2:]] or [50, 100, 150, 200, 300, 400]
tok = re.compile(r'[A-Za-z0-9_]+')
sizes = []; per_file = {}; top = []
for f in os.listdir(d):
    m = 0
    try:
        lines = open(os.path.join(d, f), errors='replace').read().split('\n')
    except (IsADirectoryError, FileNotFoundError):
        continue
    for l in lines:
        if not l.strip():
            continue
        s = max(len(tok.findall(side)) for side in l.split('\t'))
        sizes.append(s); m = max(m, s)
        top.append((s, f, l[:120]))
        if len(top) > 4000:
            top = sorted(top, reverse=True)[:20]
    per_file[f] = m
sizes.sort(); n = len(sizes)
print(f'{len(per_file)} files, {n} steps; largest side per step: max {sizes[-1]}')
for q in (0.5, 0.9, 0.99, 0.999, 0.9999):
    print(f'  quantile {q}: {sizes[min(n - 1, int(q * n))]}')
for N in Ns:
    print(f'  over {N}: steps {sum(s > N for s in sizes)}, files {sum(v > N for v in per_file.values())}')
print('largest:')
for s, f, l in sorted(top, reverse=True)[:8]:
    print(f'  {s} {f}: {l}')
