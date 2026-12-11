import os, re, sys, time, collections
# exp102 lists: unsolved goals of sets/all within D goal numbers of a sibling proved (loops/UL/hints mtime) since
# 7 Dec 05:33:09 and after the goal's last subset-era final (CLS71.log lines 6679-7005: climb.py 1695503 from
# 7 Dec 05:33:09; 7006-: 2124412 from 10 Dec 06:30:03; result lines give seconds since the climber's start)
def ep(s): return time.mktime(time.strptime(s, '%Y-%m-%d %H:%M:%S'))
starts = [(6679, 7005, ep('2026-12-07 05:33:09')), (7006, 10**9, ep('2026-12-10 06:30:03'))]
last = {}
for i, l in enumerate(open('loops/CLS71.log'), 1):
    m = re.match(r'(\S+__goal_\d+) (NO|THM) sketch-runs=\d+ total=\d+ (\d+)s', l)
    if not m: continue
    for a, b, t0 in starts:
        if a <= i <= b:
            last[m.group(1)] = max(last.get(m.group(1), 0), t0 + int(m.group(3)))
solved = {l.split('\t')[0] for l in open('loops/UL/solved.tsv')}
A = [l.strip() for l in open('sets/all') if l.strip()]
uns = [g for g in A if g not in solved]
sp = lambda g: (g.rsplit('__goal_', 1)[0], int(g.rsplit('__goal_', 1)[1]))
t_from = ep('2026-12-07 05:33:09')
recent = collections.defaultdict(list)
for g in solved:
    try: mt = os.path.getmtime('loops/UL/hints/' + g)
    except OSError: continue
    if mt >= t_from:
        o, n = sp(g); recent[o].append((mt, n))
def near(D):
    out = []
    for g in uns:
        o, n = sp(g); lf = last.get(g, 0)
        d = [abs(n - m) for mt, m in recent.get(o, []) if mt > lf]
        if d and min(d) <= D: out.append((min(d), g))
    return [g for _, g in sorted(out)]
F, R = near(3), near(10)
extra = [g for g in sys.argv[1:] if g not in R and g not in solved]
open('sets/near102first.re.tmp', 'w').write(''.join(g + '\n' for g in F))
open('sets/near102.re.tmp', 'w').write(''.join(g + '\n' for g in R + extra))
print('first', len(F), 'list', len(R), '+ relisted', len(extra), collections.Counter(sp(g)[0] for g in R).most_common(8))
