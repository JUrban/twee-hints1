#!/usr/bin/env python3
"""(16 Dec) stallsyms.py BINARY OUT.gdb [FROM_SAMPLE]: resolve exp/stallgdb.sh's samples. Each address in BINARY's text
range is mapped to the nearest symbol at or below it (nm -n; GHC's continuations are local labels, so this is the
enclosing module-level closure's code, or the code laid out just before). Prints the PC's symbol counts (exclusive) and,
per symbol, the share of samples with it anywhere in the first 200 stack words (inclusive, once per sample)."""
import bisect, collections, subprocess, sys
binp, gdbp = sys.argv[1], sys.argv[2]
first = int(sys.argv[3]) if len(sys.argv) > 3 else 0
addrs, names = [], []
for l in subprocess.run(['nm', '-n', binp], capture_output=True, text=True).stdout.splitlines():
    w = l.split()
    if len(w) == 3 and w[1] in 'tTwW':
        addrs.append(int(w[0], 16)); names.append(w[2])
lo, hi = addrs[0], addrs[-1]
def sym(a):
    if not lo <= a <= hi + 4096:
        return None
    return names[bisect.bisect_right(addrs, a) - 1]
samples, cur = [], None
for l in open(gdbp, errors='replace'):
    if l.startswith('==SAMPLE'):
        cur = {'pc': None, 'stack': []}; samples.append(cur)
    elif cur is not None and l.startswith('PC '):
        cur['pc'] = sym(int(l.split()[1], 16))
    elif cur is not None and l.startswith('S '):
        w = l.split()
        if len(w) == 3 and w[2].startswith('0x'):
            s = sym(int(w[2], 16))
            if s:
                cur['stack'].append(s)
samples = samples[first:]
n = len(samples)
print(f'{n} samples')
print('PC (exclusive):')
for s, k in collections.Counter(x['pc'] for x in samples).most_common(15):
    print(f'  {k:4d} {100 * k / n:5.1f}%  {s}')
inc = collections.Counter()
for x in samples:
    inc.update(set(x['stack']) | {x['pc']})
print('on the stack (inclusive):')
for s, k in inc.most_common(40):
    print(f'  {k:4d} {100 * k / n:5.1f}%  {s}')
