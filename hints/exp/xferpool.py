#!/usr/bin/env python3
"""exp105b (13 Dec): re-proved lemmas from originals with more axioms (exp/xfer105.py) as fill lemmas of the target
original in a climber's pool, so climb.py's --true-ab near arm offers them (run from /project/hintwork).

  xferpool.py stage T LEMMAS POOLDIR CLIMBDIR OUT      # OUT.pool (true_pool.tsv rows), OUT.prem (fillprem.tsv rows), OUT.src,
                                                       # OUT.map (climb.py --xfer: target<TAB>its labels)
  xferpool.py install CLIMBDIR OUT                     # append them; only while no climb.py runs on CLIMBDIR

LEMMAS: xfer105.py lemmas' PREFIX.lemmas (unsolved goal<TAB>its 30 nearest re-proved goals, nearest first); POOLDIR: the
validation dir (pilot.tsv THM rows). The pool rows' source column is 'xfer105' (no goal), so neither --true-ab arm of
climb.py picks them by itself (13 Dec: tagged with goals, they took a median 60 of the near arm's 60 slots); climb.py
--xfer OUT.map adds each target's own ones (its list, in order) after its usual pool and class lemmas, as the replays'
arm B did. The fillprem row's target column names the unsolved goal the lemma ranks highest for.
Only unit equations (lemmas.lemma_form); none whose formula or canonical key is already in T's pool. Labels true_N go on
from the highest in CLIMBDIR's true.tsv and true_pool.tsv. The fillprem record names no premises: the lemma was proved
from T's axioms alone (the validation run's problem is T's axiom lines and the lemma as conjecture; hints are not
axioms); OUT.src names the validation output. Tag column: xfer105.
"""
import os, re, sys, collections
sys.path.insert(0, '/project/twee/hints')
import lemmas, loop, hintlib


def pool_of(cd, T):
    forms, keys, top = set(), set(), -1
    for p in ('true.tsv', 'true_pool.tsv'):
        p = os.path.join(cd, p)
        for l in (open(p) if os.path.exists(p) else ()):
            w = l.rstrip('\n').split('\t')
            if len(w) >= 5 and w[0] == T:
                forms.add(w[2]); keys.add((w[3], w[4]))
                m = re.fullmatch(r'true_(\d+)', w[1])
                if m:
                    top = max(top, int(m[1]))
    return forms, keys, top


def main():
    a = sys.argv[1:]
    if a[0] == 'stage':
        T, lem, pool, cd, out = a[1:6]
        ok = {l.split('\t')[0] for l in open(os.path.join(pool, 'pilot.tsv')) if l.split('\t')[1] == 'THM'}
        best = {}
        for l in open(lem):
            g, xs = l.rstrip('\n').split('\t')
            for r, x in enumerate(x for x in xs.split(',') if x):
                assert x in ok, x
                k = (r, int(lemmas.split(g)[1]))
                if x not in best or k < best[x][0]:
                    best[x] = (k, g)
        forms, keys, top = pool_of(cd, T)
        first = min(g for g in open(os.path.join('sets', 'all')).read().split() if g.startswith(T + '__goal_'))
        sig = hintlib.problem_signature(first)
        rows, n = [], collections.Counter()
        for x in sorted(best, key=lambda x: (best[x][0][1], best[x][0][0], x)):
            f = lemmas.lemma_form(x) if lemmas.unit_eq(lemmas.conjecture(x) or '') else None
            if not f:
                n['not a unit equation'] += 1; continue
            body = re.sub(r'^\s*(!\s*\[[^\]]*\]\s*:\s*)+', '', f.strip())
            vs = [v.strip() for b in re.findall(r'!\s*\[([^\]]*)\]', f[:len(f) - len(body)]) for v in b.split(',')]
            f = (f'! [{",".join(vs)}] : ' if vs else '') + body   # one quantifier block, as the pool's own rows
            if body.count(' = ') != 1:
                n['no single " = "'] += 1; continue
            l_, r_ = body.split(' = ')
            key = loop.canon_key(l_.replace(' ', ''), r_.replace(' ', ''), sig)
            if f in forms or key in keys:
                n['already in the pool'] += 1; continue
            forms.add(f); keys.add(key); top += 1
            rows.append((f'true_{top}', f, key, best[x][1], x))
        with open(out + '.pool', 'w') as fp, open(out + '.prem', 'w') as fr, open(out + '.src', 'w') as fs:
            for lab, f, key, g, x in rows:
                fp.write(f'{T}\t{lab}\t{f}\t{key[0]}\t{key[1]}\txfer105\txfer105\n')
                fr.write(f'{T}\t{lab}\t{f}\t{g}\txfer105\t\n')
                fs.write(f'{T}\t{lab}\t{x}\t{os.path.join(pool, x + ".out")}\n')
        lab_of = {x: lab for lab, _, _, _, x in rows}
        with open(out + '.map', 'w') as fm:
            for l in open(lem):
                g, xs = l.rstrip('\n').split('\t')
                labs = [lab_of[x] for x in xs.split(',') if x in lab_of]
                fm.write(f'{g}\t{",".join(labs)}\n')
        tg = collections.Counter(g for _, _, _, g, _ in rows)
        print(f'{T}: {len(best)} lemma goals, {len(rows)} rows (true_{top - len(rows) + 1}..true_{top}); skipped {dict(n)}; '
              f'{len(tg)} source targets, {min(tg.values())}-{max(tg.values())} rows each')
    elif a[0] == 'install':
        cd, out = a[1], a[2]
        for p, q in (('.pool', 'true_pool.tsv'), ('.prem', 'fillprem.tsv'), ('.src', 'xfer105.tsv')):
            rows = open(out + p).read()
            with open(os.path.join(cd, q), 'a') as f:
                f.write(rows)
            print(f'{q}: +{rows.count(chr(10))} rows')


if __name__ == '__main__':
    main()
