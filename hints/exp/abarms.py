#!/usr/bin/env python3
"""(14 Dec, notes/2026-12-14-z9-tail.md) abarms.py CLIMB.TSV [FROM [TO]]: climb.py's three A/B splits on its finals.

Per target, its last final in rows FROM..TO (1-based, default all): proved (column 4 THM) or not, by the arms climb.py assigns:
--true-ab by crc32('true:'+name) % 2 (1: near, 0: first; climb.py line 568), --final-only-ab by bit 2 of crc32(name) (set: no
sketch runs, line 958), --final-hints-ab by (crc32(name) >> 3) % 3 (0 pool hints, 1 sketch hints, 2 sketch + 10 nearest
siblings, line 936); (15 Dec, exp115) --final-args-ab by crc32('args:'+name) % 2 (1: the extra args, e.g. never
renormalise; climb.py args_arm). Also the sketch runs' elapsed seconds (column 6 of rows other than final/direct/chain/listen in the range)
per target of each --final-only-ab arm."""
import sys, zlib, collections
path = sys.argv[1]; lo = int(sys.argv[2]) if len(sys.argv) > 2 else 1; hi = int(sys.argv[3]) if len(sys.argv) > 3 else 10 ** 12
rows = [l.rstrip('\n').split('\t') for i, l in enumerate(open(path), 1) if lo <= i <= hi]
fin = {}
for w in rows:
    if len(w) > 5 and w[1] == 'final':
        fin[w[0]] = (w[3] == 'THM', float(w[5] or 0))   # last final per target
def arms(t):
    c = zlib.crc32(t.encode())
    return {'true_ab': 'near' if zlib.crc32(('true:' + t).encode()) % 2 == 1 else 'first',
            'final_only': 'final only' if (c >> 2) % 2 == 1 else 'sketches',
            'final_hints': ['pool hints', 'sketch hints', 'sketch+10 sibs'][(c >> 3) % 3],
            'final_args': 'extra args' if zlib.crc32(('args:' + t).encode()) % 2 == 1 else 'as before'}
print(f'rows {lo}..{min(hi, lo + len(rows) - 1)}: targets with a final {len(fin)}, proved {sum(p for p, _ in fin.values())}')
for k in ('true_ab', 'final_only', 'final_hints', 'final_args'):
    n, p = collections.Counter(), collections.Counter()
    for g, (ok, s) in fin.items():
        a = arms(g)[k]; n[a] += 1; p[a] += ok
    print(k + ': ' + '; '.join(f'{a} {p[a]}/{n[a]} ({100 * p[a] / n[a]:.0f}%)' for a in sorted(n)))
cost = collections.Counter(); ng = collections.Counter()
for w in rows:
    if len(w) > 5 and w[0] in fin and w[1] not in ('final', 'direct', 'chain', 'listen'):
        try: cost[arms(w[0])['final_only']] += float(w[5] or 0)
        except ValueError: pass
for g in fin: ng[arms(g)['final_only']] += 1
print('sketch-run seconds per target: ' + '; '.join(f'{a} {cost[a] / ng[a]:.0f}' for a in sorted(ng)))
