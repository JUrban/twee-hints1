#!/usr/bin/env python3
"""exp104 (12 Dec): the --max-term-vars evidence, from the saved runs (no typed counts).
Usage: python3 -I exp/termvars104.py SCRATCH CLIMBER_TMP OUT.md.part  (run from /project/hintwork)
SCRATCH = ~/.config/fc1dev/scratch (gc908/, stall/ from the 12 Dec probes); CLIMBER_TMP = loops/CLS71/tmp."""
import sys, os, re, glob, collections
scratch, tmp, out = sys.argv[1], sys.argv[2], sys.argv[3]
assert out.endswith('.md.part'), out

def work(path):
    w = rts = None
    for line in open(path, errors='replace'):
        if line.startswith('WORK '):
            w = dict(x.split('=') for x in line.split()[1:])
    return w

def rts_total(path):
    for line in open(path):
        if line.split()[:1] == ['Total']:
            return float(line.split()[2].rstrip('s'))

def last_progress(path):
    p = None
    for line in open(path, errors='replace'):
        if line.startswith('PROGRESS '):
            p = dict(x.split('=') for x in line.split()[1:])
    return p

g = os.path.join(scratch, 'gc908')
L = []
w1, t1 = work(os.path.join(g, 'out.txt')), rts_total(os.path.join(g, 'rts.txt'))
w2, t2 = work(os.path.join(g, 'out2.txt')), rts_total(os.path.join(g, 'rts2.txt'))
w4, t4 = work(os.path.join(g, 'out4.txt')), rts_total(os.path.join(g, 'rts4.txt'))
L.append(f"- 908's final, e61m (production's binary and arguments, GHCRTS -M4g): {int(w1['considered']):,} critical pairs and "
         f"{int(w1['rules']):,} rules in {t1:,.0f} s CPU (--max-cpu 3000); a second run, --max-cpu 450: {int(w2['considered']):,} in {t2:,.0f} s.")
L.append(f"- the same with e61v --max-term-vars 16: {int(w4['considered']):,} critical pairs and {int(w4['rules']):,} rules in {t4:,.0f} s CPU.")
for d in sorted(glob.glob(os.path.join(scratch, 'stall', '*'))):
    a, b = os.path.join(d, 'v0.txt'), os.path.join(d, 'v16.txt')
    if os.path.exists(a) and os.path.exists(b):
        same = open(a, 'rb').read() == open(b, 'rb').read()
        wa = work(a)
        L.append(f"- {os.path.basename(d)}'s final (inputs of the running final), e61v without and with --max-term-vars 16 to "
                 f"{int(wa['considered']):,} critical pairs: output {'byte-identical' if same else 'DIFFERENT'} ({int(wa['rules']):,} rules).")
c = collections.Counter(); seen = set(); files = glob.glob(os.path.join(tmp, '*.hints'))
for f in files:
    for line in open(f):
        if line not in seen:
            seen.add(line); c[len(set(re.findall(r'\bX\d+\b', line)))] += 1
L.append(f"- distinct variables per hint over the {len(files)} hint lists in {tmp} ({len(seen):,} distinct hints, from proofs): "
         f"at most {max(c)}; " + ', '.join(f'{k}: {c[k]}' for k in sorted(c) if k >= 8) + '.')
open(out, 'w').write('\n'.join(L) + '\n')
print('\n'.join(L))
