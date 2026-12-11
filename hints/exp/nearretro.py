import os, re, time, collections
# retrospective: subset-era rung finals (CLS71.log 6679-) by distance to the nearest sibling solved before the final
# started, and to the nearest solved after the goal's previous final ("new" sibling). Sibling solve time = hints mtime.
def ep(s): return time.mktime(time.strptime(s, '%Y-%m-%d %H:%M:%S'))
starts = [(6679, 7005, ep('2026-12-07 05:33:09')), (7006, 7088, ep('2026-12-10 06:30:03')), (7089, 10**9, ep('2026-12-11 00:33:40'))]
sp = lambda g: (g.rsplit('__goal_', 1)[0], int(g.rsplit('__goal_', 1)[1]))
# final wall times from climb.tsv rows (subset era: rows from 60858)
wall = collections.defaultdict(list)
for i, l in enumerate(open('loops/CLS71/climb.tsv'), 1):
    if i < 60858: continue
    w = l.rstrip('\n').split('\t')
    if len(w) > 5 and w[1] == 'final':
        try: wall[w[0]].append(float(w[5]))
        except ValueError: pass
fins = []
for i, l in enumerate(open('loops/CLS71.log'), 1):
    m = re.match(r'(\S+__goal_\d+) (NO|THM) sketch-runs=\d+ total=\d+ (\d+)s', l)
    if not m: continue
    for a, b, t0 in starts:
        if a <= i <= b:
            fins.append((m.group(1), m.group(2), t0 + int(m.group(3))))
solved_t = {}
for g in os.listdir('loops/UL/hints'):
    if '__goal_' in g:
        solved_t[g] = os.path.getmtime('loops/UL/hints/' + g)
byo = collections.defaultdict(list)
for g, t in solved_t.items():
    o, n = sp(g); byo[o].append((t, n))
prev = {}
rows = []
for g, res, tend in sorted(fins, key=lambda x: x[2]):
    o, n = sp(g)
    w = wall[g].pop(0) if wall[g] else 2560
    ts = tend - w
    p = prev.get(g, 0)
    d_any = min([abs(n - m) for t, m in byo[o] if t < ts and m != n] or [999])
    d_new = min([abs(n - m) for t, m in byo[o] if p < t < ts and m != n] or [999])
    d_48 = min([abs(n - m) for t, m in byo[o] if ts - 48*3600 < t < ts and m != n] or [999])
    proved = res == 'THM'
    rows.append((g, proved, d_any, d_new, d_48, p > 0))
    prev[g] = tend
def tab(name, k, cuts=(1, 3, 10, 30, 998)):
    c = collections.Counter(); t = collections.Counter()
    for r in rows:
        b = next(x for x in cuts + (999,) if r[k] <= x)
        c[b] += 1; t[b] += r[1]
    print(name, '  '.join(f'<={b}: {t[b]}/{c[b]}' for b in cuts + (999,) if c[b]))
print('finals', len(rows), 'proved', sum(r[1] for r in rows))
tab('nearest solved sibling', 2)
tab('nearest sibling solved after previous final', 3)
tab('nearest sibling solved in the 48 h before', 4)
rep = [r for r in rows if r[5]]
print('finals with an earlier subset-era final', len(rep), 'proved', sum(r[1] for r in rep))
import sys
if len(sys.argv) > 1:   # append the tables to the note named (exp102)
    def line(k, cuts=(1, 3, 10, 30, 998)):
        c = collections.Counter(); t = collections.Counter()
        for r in rows:
            b = next(x for x in cuts + (999,) if r[k] <= x)
            c[b] += 1; t[b] += r[1]
        return ', '.join(f'{"none" if b == 999 else ("≤" + str(b))} {t[b]}/{c[b]}' for b in cuts + (999,) if c[b])
    n = open(sys.argv[1]).read()
    assert n.endswith('**Results.**\n'), repr(n[-60:])
    with open(sys.argv[1], 'a') as f:
        f.write(f"\n*Retrospective (11 Dec 04:40, exp/nearretro.py, run from /project/hintwork).* The subset-era rung's "
                f"{len(rows)} finals (CLS71.log line 6679 on; {sum(r[1] for r in rows)} proved by the final itself) by goal-number "
                f"distance to the nearest sibling solved before the final started (loops/UL/hints mtime; a rewritten hints file "
                f"looks newer than its proof): {line(2)}. To the nearest sibling solved in the 48 h before: {line(4)}. Being near "
                f"a proved sibling matters (nothing proved beyond 10), and a sibling proved within 48 h at distance ≤3 is "
                f"the best signal seen, on few finals. climb.py's --reclimb-changed K is the live form of this: a goal gets "
                f"another final when its K nearest proven siblings change.\n")
