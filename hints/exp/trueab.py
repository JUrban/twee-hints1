#!/usr/bin/env python3
"""trueab.py DIR FROM_ROW [fo] (exp97, 29 Nov): the fill-lemma pool A/B (climb.py --true-ab) of a climber since climb.tsv
row FROM_ROW (1-based; CLS71 46543, CLQ83 11479). Arms by crc32("true:"+target) odd (the nearest goals' 60 fill lemmas)
or even (the first 60), and with fo (the climber has --final-only-ab) by crc32 bit 2 (final only, no sketch runs).
Per arm: targets with a final, finals, proved, the targets' climb.tsv seconds (all their rows from FROM_ROW), proved
per hour; and the proofs (used.tsv, tag final or direct, from the same start) that used a pool lemma (true_N, N >= 60)."""
import collections, re, sys, zlib
D, R0 = sys.argv[1], int(sys.argv[2])
FO = len(sys.argv) > 3 and sys.argv[3] == 'fo'   # the climber runs --final-only-ab (CLS71)
def arm(t):
    a = 'near' if zlib.crc32(('true:' + t).encode()) % 2 == 1 else 'first60'
    if FO and (zlib.crc32(t.encode()) >> 2) % 2 == 1:
        a += '/final-only'
    return a
rows = open(f'{D}/climb.tsv').read().split('\n')[R0 - 1:]
sec = collections.Counter(); fin = collections.defaultdict(list)
for l in rows:
    w = l.split('\t')
    if len(w) < 6:
        continue
    try:
        sec[w[0]] += float(w[5])
    except ValueError:
        pass
    if w[1] == 'final':
        fin[w[0]].append(w[3])
tab = collections.defaultdict(lambda: [0, 0, 0, 0.0])
for t, L in fin.items():
    x = tab[arm(t)]; x[0] += 1; x[1] += len(L); x[2] += L.count('THM'); x[3] += sec[t]
for a, (n, f, p, s) in sorted(tab.items()):
    print(f'{a:20s} targets {n:4d} finals {f:4d} proved {p:3d}  {s / 3600:7.1f} h  {p / max(s / 3600, 1e-9):.2f} per h')
# pool lemmas in proofs: used.tsv rows of the targets with a final since FROM_ROW
pu = collections.Counter(); tot = collections.Counter()
for l in open(f'{D}/used.tsv'):
    w = l.rstrip('\n').split('\t')
    if len(w) >= 3 and w[0] in fin and w[1] in ('final', 'direct'):
        tot[arm(w[0])] += 1
        pu[arm(w[0])] += any(int(m[1]) >= 60 for m in re.finditer(r'\btrue_(\d+)\b', w[2]))
for a in sorted(tot):
    print(f'{a:20s} real proofs {tot[a]:3d}, with a pool lemma (true_N, N >= 60) {pu[a]:3d}')
