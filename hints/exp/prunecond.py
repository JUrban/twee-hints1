#!/usr/bin/env python3
"""prunecond.py [--do] [--keep 3] [--dir /project/hintwork/cond/PLNL]

(29 Nov; the user, on the 12 GB of cond/PLNL: "yes, do all three") The plain live loop (abs/plainlive8.sh) writes
the problem of every run, DIR/c<k><S>/p/<goal>.p (axioms, up to 130 sibling and 400 kNN lemmas, about 30 KB), each
cycle (every 30 min) for each sweep S (N, H, W). They are read only (1) by the next cycle of the same S, through
--prev (condprove.py compares a failed goal's new problem with the previous one), and (2) by condimport.py for the
THM rows (which keeps its own copy in loops/CI2/p). This deletes p/<goal>.p of the rows that are not THM (NO, SAME,
TIMEOUT) in every cycle dir except the newest KEEP of each sweep letter; results.tsv, the logs, proofs, the THM rows'
problems and the hints files are kept. Only listed files are unlinked.

Without --do: the counts. With --do: the deletion, and a line per cycle dir to DIR/pruned.tsv (dir, files, bytes)."""
import collections, os, re, sys, time
a = sys.argv[1:]
def opt(k, d):
    global a
    if k in a:
        i = a.index(k); v = a[i + 1]; a = a[:i] + a[i + 2:]; return v
    return d
D = opt('--dir', '/project/hintwork/cond/PLNL'); KEEP = int(opt('--keep', '3')); DO = '--do' in a
cyc = collections.defaultdict(list)
for x in os.listdir(D):
    m = re.fullmatch(r'c(\d+)([A-Z]+)', x)
    if m and os.path.isdir(os.path.join(D, x)):
        cyc[m[2]].append((int(m[1]), x))
nf = nb = 0; rows = []
for S, L in sorted(cyc.items()):
    for k, x in sorted(L)[:-KEEP] if len(L) > KEEP else []:
        d = os.path.join(D, x); res = os.path.join(d, 'results.tsv')
        if not os.path.exists(res):
            continue
        thm = {l.split('\t')[0] for l in open(res) if l.split('\t')[1:2] == ['THM']}
        pd = os.path.join(d, 'p')
        if not os.path.isdir(pd):
            continue
        fs = [f for f in os.listdir(pd) if f.endswith('.p') and f[:-2] not in thm and f[:-4] not in thm]
        b = 0
        for f in fs:
            p = os.path.join(pd, f); b += os.path.getsize(p)
            if DO:
                os.unlink(p)
        if fs:
            rows.append(f'{x}\t{len(fs)}\t{b}\n'); nf += len(fs); nb += b
print(f'prunecond: {nf} problem files of failed runs in {len(rows)} cycle dirs ({nb/2**30:.1f} GB)'
      f'{" deleted" if DO else " to delete"}; kept the newest {KEEP} cycles of each of {", ".join(sorted(cyc))} '
      f'{time.strftime("%d %H:%M:%S")}', flush=True)
if DO and rows:
    with open(os.path.join(D, 'pruned.tsv'), 'a') as f:
        f.writelines(rows)
