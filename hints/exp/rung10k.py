import os, re, sys, collections
# exp103 list: unsolved goals of sets/all by goal-number distance to the nearest solved sibling (<= D), nearest first,
# then the most recently proved nearest sibling first (loops/UL/hints mtime)
D = int(sys.argv[1]); OUT = sys.argv[2]
assert OUT.endswith('.re.tmp')
solved = {l.split('\t')[0] for l in open('loops/UL/solved.tsv')}
A = [l.strip() for l in open('sets/all') if l.strip()]
sp = lambda g: (g.rsplit('__goal_', 1)[0], int(g.rsplit('__goal_', 1)[1]))
byo = collections.defaultdict(list)
for g in solved:
    if '__goal_' in g and os.path.exists('loops/UL/hints/' + g):
        o, n = sp(g); byo[o].append((n, os.path.getmtime('loops/UL/hints/' + g)))
rows = []
for g in A:
    if g in solved: continue
    o, n = sp(g)
    c = [(abs(n - m), -t) for m, t in byo[o] if m != n]
    if c:
        d, mt = min(c)
        if d <= D: rows.append((d, mt, g))
rows.sort()
open(OUT, 'w').write(''.join(g + '\n' for _, _, g in rows))
print(len(rows), collections.Counter(d for d, _, _ in rows), collections.Counter(sp(g)[0] for _, _, g in rows).most_common(8))
