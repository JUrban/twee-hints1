#!/usr/bin/env python3
"""prunestates.py [--do] [--only-ul] [--days 7] [--root /project/hintwork/loops]

(29 Nov; the user, asked whether the 1.6 TB of saved twee search states in loops/*/states could be needed later:
"yes, go ahead") Delete the saved states (DIR/states/<goal>.bin, written by loop.py --dump-state so that a goal's
next run can continue the search) that nothing will read:
  * in every loop dir that no running process names (/proc/*/cmdline, loops/NAME) and whose states/ was not
    written for DAYS days: every state;
  * in loops/UL (production): the states of goals in its solved.tsv.
A state is kept when it is the only input its proof can be reproduced from: the dir proved the goal (DIR/solved.tsv)
by a run that loaded a state (the kept output DIR/r*/out/<goal> or DIR/out/<goal> has a RESUMETIME line with
load > 0) and no dir printed a proof of the goal (loops/*/proofs/<goal> with "RESULT: Theorem" and no climber
assumption, assume_*: a climber's sketch proof is not one). (29 Nov, the user: "yes, delete them and widen the
hourly loop") Before, only DIR's own proofs/ counted, which kept 1,350 states (228 GB) of goals with a printed
proof in another dir. A dir's age is its newest state file's mtime (states/'s own mtime changes when a state is
deleted). Other dirs that running processes name are not
touched. Only listed files are unlinked (no recursive removal); a proof job's hard link (DIR/proofq/<job>/) keeps
its own copy.

Without --do: the counts. With --do: every deleted path and its size to ROOT/STATES_PRUNED.<date>.tsv first,
then os.unlink of each, with a progress line every 5,000 files."""
import glob, os, re, sys, time
a = sys.argv[1:]
def opt(k, d):
    global a
    if k in a:
        i = a.index(k); v = a[i + 1]; a = a[:i] + a[i + 2:]; return v
    return d
ROOT = opt('--root', '/project/hintwork/loops'); DAYS = float(opt('--days', '7')); DO = '--do' in a
# (29 Nov, the user: stop the regrowth) --only-ul: loops/UL alone (its solved goals' states), for the hourly
# maintenance loop abs/prune.sh
ONLY_UL = '--only-ul' in a
named = set()
for p in os.listdir('/proc'):
    if p.isdigit():
        try:
            c = open(f'/proc/{p}/cmdline', 'rb').read().decode(errors='replace')
        except OSError:
            continue
        named |= set(re.findall(r'loops/([A-Za-z0-9_]+)', c))
now = time.time()
PROOFS = {}   # goal -> its printed proofs in every loop dir
for pd in glob.glob(os.path.join(ROOT, '*', 'proofs')):
    try:
        names = os.listdir(pd)
    except OSError:
        continue
    for g_ in names:
        PROOFS.setdefault(g_, []).append(os.path.join(pd, g_))
def printed(g):
    """some loop dir printed a complete proof of G without a climber's assumptions"""
    for p in PROOFS.get(g, ()):
        try:
            t = open(p, errors='replace').read()
        except OSError:
            continue
        if 'RESULT: Theorem' in t and 'assume_' not in t:
            return True
    return False
def newest(sd):
    """the newest state file's mtime (0 when there is none)"""
    m = 0
    for e in os.scandir(sd):
        if e.is_file(follow_symlinks=False):
            m = max(m, e.stat(follow_symlinks=False).st_mtime)
    return m
RT = re.compile(r'RESUMETIME load=([0-9.eE+-]+)')
def resumed(d, g):
    """the kept output of D's proof of G loaded a state"""
    for f in glob.glob(os.path.join(d, 'r*', 'out', g)) + glob.glob(os.path.join(d, 'out', g)):
        try:
            m = RT.search(open(f, errors='replace').read())
        except OSError:
            continue
        if m and float(m[1]) > 0:
            return True
    return False
dele, keep, skip = [], [], []
for sd in sorted(glob.glob(os.path.join(ROOT, '*', 'states'))):
    d = os.path.dirname(sd); name = os.path.basename(d)
    if ONLY_UL and name != 'UL':
        continue
    if name == 'UL':
        mode = 'solved'
    elif name in named:
        skip.append(name); continue
    elif (now - newest(sd)) / 86400 < DAYS:
        skip.append(name); continue
    else:
        mode = 'all'
    solved = set()
    if os.path.exists(os.path.join(d, 'solved.tsv')):
        solved = {l.split('\t')[0] for l in open(os.path.join(d, 'solved.tsv')) if l.strip()}
    for f in os.listdir(sd):
        p = os.path.join(sd, f)
        if not os.path.isfile(p):
            continue
        g = f[:-4] if f.endswith('.bin') else f
        if mode == 'solved' and g not in solved:
            continue
        if g in solved and resumed(d, g) and not printed(g):
            keep.append(p); continue
        dele.append((p, os.path.getsize(p)))
gb = sum(s for _, s in dele) / 2**30
print(f'prunestates: {len(dele)} states to delete ({gb:.0f} GB); kept {len(keep)} (the input of a resumed proof '
      f'without a printed one); {len(skip)} state dirs not touched (named by a running process or written in the last '
      f'{DAYS:g} days)', flush=True)
for p in keep:
    print('keep', p)
if DO:
    lst = os.path.join(ROOT, f'STATES_PRUNED.{time.strftime("%Y-%m-%d")}.tsv')
    with open(lst, 'a') as f:
        f.writelines(f'{p}\t{s}\n' for p, s in dele)
    done = freed = 0
    for p, s in dele:
        try:
            os.unlink(p); done += 1; freed += s
        except FileNotFoundError:
            pass
        if done % 5000 == 0 and done:
            print(f'prunestates: {done} deleted, {freed/2**30:.0f} GB, {time.strftime("%H:%M:%S")}', flush=True)
    print(f'prunestates: done, {done} deleted, {freed/2**30:.0f} GB freed; list {lst} {time.strftime("%H:%M:%S")}', flush=True)
