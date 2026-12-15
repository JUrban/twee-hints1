#!/usr/bin/env python3
"""(15 Dec, exp112) z9dlist.py OUT.re: production's unsolved goals ordered for 2,560 s finals in Z9T's context (run from
/project/hintwork; notes/2026-12-15-z9-context.md).

For each unsolved goal of sets/all (not in loops/UL/solved.tsv, not in sets/cls71f.excl): its 8 production-solved siblings
nearest by goal number (the __goal_N names, allowed for scheduling); score = the mean over them of [Z9T also solved it] x
(1 - Jaccard of the two hints files' lines), i.e. how different, but present, Z9T's hint context is. Highest first; ties by
crc32 of the name. Prints the score quartiles and the count per original."""
import collections, os, sys, zlib
out = sys.argv[1]
assert out.endswith('.re')
U_ = {l.split('\t')[0] for l in open('loops/UL/solved.tsv')}
Z = {l.split('\t')[0] for l in open('loops/Z9T/solved.tsv')}
X = {l.strip() for l in open('sets/cls71f.excl') if l.strip()}
A = [g.strip() for g in open('sets/all') if g.strip()]
def split(g):
    o, k = g.rsplit('__goal_', 1)
    return o, int(k)
by = collections.defaultdict(list)
for g in A:
    if g in U_:
        o, k = split(g); by[o].append(k)
def lines(p):
    try:
        return {l.rstrip('\n') for l in open(p) if l.strip()}
    except OSError:
        return set()
sc = {}
for g in A:
    if g in U_ or g in X:
        continue
    o, k = split(g)
    near = sorted(by[o], key=lambda j: (abs(j - k), j))[:8]
    s = []
    for j in near:
        n = f'{o}__goal_{j}'
        if n not in Z:
            s.append(0.0); continue
        a, b = lines('loops/UL/hints/' + n), lines('loops/Z9T/hints/' + n)
        s.append(1 - len(a & b) / max(1, len(a | b)))
    sc[g] = sum(s) / len(s) if s else 0.0
L = sorted(sc, key=lambda g: (-sc[g], zlib.crc32(g.encode())))
with open(out, 'w') as f:
    f.writelines(g + '\n' for g in L)
v = sorted(sc.values())
print(f'{len(L)} goals -> {out}; score min {v[0]:.2f} q1 {v[len(v)//4]:.2f} median {v[len(v)//2]:.2f} q3 {v[3*len(v)//4]:.2f} max {v[-1]:.2f}')
print('first 60 by original:', collections.Counter(split(g)[0] for g in L[:60]).most_common())
print('all by original:', collections.Counter(split(g)[0] for g in L).most_common(10))
