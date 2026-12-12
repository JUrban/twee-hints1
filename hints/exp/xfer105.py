#!/usr/bin/env python3
"""exp105 (12 Dec): lemmas from originals with MORE axioms, checked by re-proof.

A goal statement is a universally quantified equation (no Skolem constants), so a goal G proved in original O is a
theorem of every original T whose axioms include those G's proof used. Which ones those are is not recorded (every
axiom is named sos), so instead G is re-proved under T's axioms, guided by G's own proof steps (loops/UL/hints/G):
a proof found there is a proof in T. Candidates: solved goals of originals O with Ax(O) not a subset of Ax(T) and at
most K axioms outside Ax(T), whose statement is neither one of T's proved goals nor a proved goal of a subset
original (those are offered already).

  xfer105.py pilot T K N OUT [--time S] [-j J] [--seed R]   # N random candidates; OUT/<G>.p, OUT/<G>.out, OUT/pilot.tsv
Run from /project/hintwork. Uses only the benchmark's problem files and our own proofs.
"""
import os, re, sys, random, subprocess, collections
from concurrent.futures import ThreadPoolExecutor

P = '/project/AIM60k/problems/tptp'
HW = '/project/hintwork'
TWEE = '/project/bin/twee-e61v'


def canon(s):
    vs = {}
    return re.sub(r'\b[A-Z]\w*\b', lambda m: vs.setdefault(m.group(0), 'X%d' % len(vs)), s)


def load():
    solved = {l.split('\t')[0] for l in open(os.path.join(HW, 'loops/UL/solved.tsv'))}
    by = collections.defaultdict(list)
    for g in open(os.path.join(HW, 'sets/all')).read().split():
        by[g.split('__goal_')[0]].append(g)
    ax, axlines = {}, {}
    for o, gs in by.items():
        t = open(os.path.join(P, gs[0] + '.p')).read()
        lines = re.findall(r'^cnf\(sos,axiom,.*\)\.$', t, re.M)
        axlines[o] = lines
        ax[o] = frozenset(canon(l[len('cnf(sos,axiom,'):-2]) for l in lines)
    return solved, by, ax, axlines


def conj(g):
    t = open(os.path.join(P, g + '.p')).read()
    m = re.search(r'^fof\(goals,conjecture,.*\)\.$', t, re.M)
    return m.group(0) if m else None


def key(line):
    return canon(re.sub(r'(! \[\w+\] : )+', '', line))


def candidates(T, K, solved, by, ax):
    own = {key(conj(g)) for g in by[T] if g in solved}
    sub = {key(conj(g)) for o in by if o != T and ax[o] <= ax[T] for g in by[o] if g in solved}
    c = {}
    for o in sorted(by):
        if o == T or ax[o] <= ax[T] or len(ax[o] - ax[T]) > K:
            continue
        for g in by[o]:
            if g in solved and os.path.exists(os.path.join(HW, 'loops/UL/hints', g)):
                s = conj(g)
                k = key(s)
                if k not in own and k not in sub and k not in c:
                    c[k] = g
    return sorted(c.values())


def prove(args):
    g, T, axl, out, time_ = args
    p = os.path.join(out, g + '.p')
    with open(p, 'w') as f:
        f.write('\n'.join(axl) + '\n' + conj(g) + '\n')
    cmd = [TWEE, p, '--max-time', str(time_), '--abstract-time', '2000', '--quiet', '--no-proof',
           '--conditional-encoding', 'fresh', '--ground-joining-branch-limit', '100', '--max-term-vars', '16',
           '--max-cpu', str(30 * time_), '--hints-file', os.path.join(HW, 'loops/UL/hints', g)]
    r = subprocess.run(cmd, capture_output=True, text=True, env=dict(os.environ, GHCRTS='-M2g'))
    o = r.stdout + r.stderr
    open(os.path.join(out, g + '.out'), 'w').write(o)
    thm = 'RESULT: Theorem' in o or 'RESULT: Unsatisfiable' in o
    w = re.search(r'WORK considered=(\d+)', o)
    return g, thm, int(w.group(1)) if w else -1


def main():
    a = sys.argv[1:]
    opt = lambda n, d: type(d)(a[a.index(n) + 1]) if n in a else d
    if a[0] == 'pilot':
        T, K, N, out = a[1], int(a[2]), int(a[3]), a[4]
        time_, J, seed = opt('--time', 5.0), opt('-j', 8), opt('--seed', 105)
        assert not os.path.exists(os.path.join(out, 'pilot.tsv')), out
        os.makedirs(out, exist_ok=True)
        solved, by, ax, axl = load()
        c = candidates(T, K, solved, by, ax)
        random.Random(seed).shuffle(c)
        pick = c[:N]
        with ThreadPoolExecutor(J) as ex:
            res = list(ex.map(prove, [(g, T, axl[T], out, time_) for g in pick]))
        with open(os.path.join(out, 'pilot.tsv'), 'w') as f:
            for g, thm, cps in res:
                f.write(f'{g}\t{"THM" if thm else "NO"}\t{cps}\t{len(ax[g.split("__goal_")[0]] - ax[T])}\n')
        n = sum(t for _, t, _ in res)
        print(f'{T} K={K}: {len(c)} candidates; pilot {len(pick)} at {time_} s: {n} re-proved')
    elif a[0] == 'lemmas':
        # lemmas T POOLDIR K TRUSTED OUTPREFIX [--goals FILE]: for each unsolved goal (or each goal of FILE) of T (not in TRUSTED), the K re-proved goals of
        # POOLDIR/pilot.tsv nearest to it (Jaccard of hintsel.goal_features, as lemmas.LemmaIndex) ->
        # OUTPREFIX.only (the goals), OUTPREFIX.lemmas (goal<TAB>lemma goals, for condprove.py --lemmas-file
        # --lemmas-xfer), OUTPREFIX.hints (goal<TAB>their proof-step files, for --hints-map)
        T, pool, K, tr, pre = a[1], a[2], int(a[3]), a[4], a[5]
        sys.path.insert(0, '/project/twee/hints')
        import hintsel
        trusted = {l.split()[0] for l in open(tr) if l.strip()}
        goals = [g for g in open(os.path.join(HW, 'sets/all')).read().split()
                 if g.split('__goal_')[0] == T and g not in trusted]
        if '--goals' in a:
            # (replay test) these goals instead, solved or not: the pool never holds a statement of T's proved goals
            goals = [l.strip() for l in open(a[a.index('--goals') + 1]) if l.strip()]
        ok = [l.split('\t')[0] for l in open(os.path.join(pool, 'pilot.tsv')) if l.split('\t')[1] == 'THM']
        F = {m: frozenset(hintsel.goal_features(m, 3)) for m in ok + goals}
        with open(pre + '.only', 'w') as fo, open(pre + '.lemmas', 'w') as fl, open(pre + '.hints', 'w') as fh:
            for g in goals:
                sc = sorted(((len(F[g] & F[m]) / max(1, len(F[g] | F[m])), m) for m in ok), key=lambda x: (-x[0], x[1]))
                top = [m for _, m in sc[:K]]
                fo.write(g + '\n')
                fl.write(g + '\t' + ','.join(top) + '\n')
                fh.write(g + '\t' + ','.join(os.path.join(HW, 'loops/UL/hints', m) for m in top) + '\n')
        print(f'{T}: {len(goals)} unsolved goals, {len(ok)} re-proved lemmas, top {K} each -> {pre}.*')


if __name__ == '__main__':
    main()
