#!/usr/bin/env python3
"""(19 Dec) changedfirst.py LIST CLIMBDIR LIVE OUT: the goals of LIST (a climber's --reclimb list) that are unsolved in
LIVE/solved.tsv and whose original gained a proof (LIVE/hints/<goal> mtime) after their last final's input in
CLIMBDIR/tmp (<goal>.l.p or <goal>.p mtime), nearest new sibling first, written to OUT (one goal per line, then a tab and
the distance, the count of new sibling proofs and their goal numbers): a --reclimb-first file for the climber's next
round. Why: mbol_to_nil3 659's 10th final proved it in 232 s on 2,772 steps of 660's proof (proved after its 9th final);
nil3_24 480's last final began 44 min before 478's proof. On 5 Dec, second finals after their siblings' proofs proved 26
of 456, third ones in unchanged contexts 1 of 157 (climb.py --reclimb-changed). Writes OUT.new, then renames it."""
import collections, glob, os, sys, time

lst, cdir, live, outp = sys.argv[1:5]
L = [l.split()[0] for l in open(lst) if l.strip()]
sol = {l.split('\t')[0] for l in open(os.path.join(live, 'solved.tsv'))}
byorig = collections.defaultdict(list)
for g in sol:
    try:
        byorig[g.split('__goal_')[0]].append((os.path.getmtime(os.path.join(live, 'hints', g)), g))
    except OSError:
        pass
out = []
for g in dict.fromkeys(L):
    if g in sol:
        continue
    fs = glob.glob(os.path.join(cdir, 'tmp', g + '.l.p')) + glob.glob(os.path.join(cdir, 'tmp', g + '.p'))
    if not fs:
        continue
    t = max(os.path.getmtime(f) for f in fs)
    o, n = g.split('__goal_')
    newer = sorted((int(s.split('__goal_')[1]) for m, s in byorig[o] if m > t), key=lambda k: abs(k - int(n)))
    if newer:
        out.append((abs(newer[0] - int(n)), g, newer, time.strftime('%d %H:%M', time.localtime(t))))
out.sort()
with open(outp + '.new', 'w') as f:
    for d, g, newer, t in out:
        f.write(f'{g}\t{d}\t{len(newer)}\t{",".join(map(str, newer))}\t{t}\n')
os.replace(outp + '.new', outp)
print(f'{len(out)} of {len(L)} list goals: unsolved, with a sibling proved after their last final input -> {outp}')
