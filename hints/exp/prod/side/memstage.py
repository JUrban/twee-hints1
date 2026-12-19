#!/usr/bin/env python3
"""(13 Dec) memstage.py PARENT STOP_GB RESUME_GB [LOG [POLL]]: keep a climber's twee children under abs/memwatch.py's 45 GB total by
pausing, not killing. Every 30 s: with all my twee processes at STOP_GB or more and 2+ of PARENT's twee children running,
SIGSTOP the running child that has used over 1,800 s CPU with the smallest RSS (frozen small; the others go on growing),
else the largest running one; with the total at RESUME_GB or less, SIGCONT the stopped child with the most CPU (the closest
to its cap). A stopped twee keeps its RSS but not its growth, and twee's CPU cap does not count the pause (climb.tsv's
elapsed column does). Ends when PARENT ends, after resuming every stopped child. Log: LOG (default loops/memstage.log).
Before stopping PARENT by hand, stop this first (a stopped child of a killed climber would wait forever).
POLL (15 Dec): seconds between checks (default 30; still 60 s after a stop or resume, as a stopped child keeps its RSS
and a shorter wait would stop the next one at once). At 30 s, memwatch (every 0.5 s)
killed a 4.7 GB final at 10:49:33 on 15 Dec: the total went from under 41 GB to over 45 GB between two checks.
(15 Dec 19:55) At start, PARENT's children already stopped (T) are adopted as this one's, so a restarted memstage resumes
them; before, it never did. And RESUME_GB close to STOP_GB (39 against 41): a stopped child's RSS stays in the total, so
resuming it adds only its growth; at 33 GB, six stopped CLS71 finals (26 GB) kept the total above the line with 3 of 11
finals running (19:40-19:52 on 15 Dec, after a restart had started all 8 finals together).
(19 Dec) NEAR (6th argument, default 4800 s CPU): a running child at NEAR s CPU or more is never stopped. It is within
reach of the finals' 5,200 s cap and ends soon, freeing its RSS; stopped, it held it. On 18-19 Dec 00:35-00:59 the rule
above stopped two finals at 5,183 and 5,500 s CPU (17.6 GB) with 5 others, the total stayed over RESUME_GB, and CLS71 ran
1 of 8 finals for 24 minutes. With every running child near its cap, none is stopped."""
import os, signal, subprocess, sys, time

par, stop_gb, res_gb = int(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3])
logp = sys.argv[4] if len(sys.argv) > 4 else 'loops/memstage.log'
poll = float(sys.argv[5]) if len(sys.argv) > 5 else 30.0
near = float(sys.argv[6]) if len(sys.argv) > 6 else 4800.0
assert res_gb < stop_gb


def log(m):
    with open(logp, 'a') as f:
        f.write(time.strftime('%d %H:%M:%S ') + m + '\n')


def procs():
    out = subprocess.run(['ps', '-u', str(os.getuid()), '-o', 'pid=,ppid=,stat=,times=,rss=,comm=,args='],
                         capture_output=True, text=True).stdout
    r = []
    for l in out.splitlines():
        w = l.split(None, 6)
        if len(w) >= 6 and 'twee' in w[5]:
            name = next((os.path.basename(x) for x in (w[6].split() if len(w) > 6 else []) if x.endswith('.p')), '?')
            r.append(dict(pid=int(w[0]), ppid=int(w[1]), stat=w[2], cpu=int(w[3]), rss=int(w[4]) / 1048576, name=name))
    return r


def alive(p):
    try:
        os.kill(p, 0)
        return True
    except OSError:
        return False


log(f'start: parent {par}, stop at {stop_gb} GB, resume at {res_gb} GB, every {poll:g} s, never past {near:g} s CPU')
mine = set()   # the children this paused
for p_ in procs():
    if p_['ppid'] == par and p_['stat'].startswith('T'):
        mine.add(p_['pid']); log(f'adopted stopped {p_["pid"]} {p_["name"]} ({p_["rss"]:.1f} GB, {p_["cpu"]} s CPU)')
while alive(par):
    ps = procs()
    tot = sum(p['rss'] for p in ps)
    kids = [p for p in ps if p['ppid'] == par]
    run = [p for p in kids if not p['stat'].startswith('T')]
    stp = [p for p in kids if p['stat'].startswith('T') and p['pid'] in mine]
    cand = [p for p in run if p['cpu'] < near]
    if tot >= stop_gb and len(run) >= 2 and cand:
        old = [p for p in cand if p['cpu'] >= 1800]
        v = min(old, key=lambda p: p['rss']) if old else max(cand, key=lambda p: p['rss'])
        os.kill(v['pid'], signal.SIGSTOP); mine.add(v['pid'])
        log(f'twee {tot:.1f} GB: stopped {v["pid"]} {v["name"]} ({v["rss"]:.1f} GB, {v["cpu"]} s CPU); running {len(run) - 1}')
        time.sleep(60)
        continue
    if tot <= res_gb and stp:
        v = max(stp, key=lambda p: p['cpu'])
        os.kill(v['pid'], signal.SIGCONT); mine.discard(v['pid'])
        log(f'twee {tot:.1f} GB: resumed {v["pid"]} {v["name"]} ({v["rss"]:.1f} GB, {v["cpu"]} s CPU)')
        time.sleep(60)
        continue
    time.sleep(poll)
for p in sorted(mine):
    if alive(p):
        os.kill(p, signal.SIGCONT)
        log(f'parent ended: resumed {p}')
log('end')
