#!/usr/bin/env python3
"""Veroff-style hint loop for twee on AIM60k.

Round 0 runs every problem of the set without hints (unless --init DIR
imports an earlier loop's state). Each later round runs every unsolved
problem with a pool of hints taken from the proofs found so far, and adds
the proofs it finds to the pool.

usage: loop.py SET DIR [--rounds N] [--timeout S] [-j N] [--twee BIN]
               [--args "..."] [--pool original|all] [--aux]
"""
import argparse, collections, heapq, json, math, os, random, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed, wait, FIRST_COMPLETED
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hintlib
import given as givenlib

VENV_PY = '/project/hintwork/venv/bin/python'

PROB = hintlib.PROB
HERE = os.path.dirname(os.path.abspath(__file__))

def orig_of(name):
    return name.split('__goal_')[0]

def canon_key(l, r, sig):
    a = hintlib.generalize(l, r, sig)
    b = hintlib.generalize(r, l, sig)
    return min(a, b)

_UNF_CACHE = {}   # (run_one, unfolded runs) repr of a definition set -> {hint side: its unfolding}

_GS_SKEL = re.compile(r'\b[A-Z]\w*|\s')   # (--given-scan's prefilter: variables and spaces out)


class Loop:
    def __init__(self, a):
        self.a = a
        self.dir = a.dir
        os.makedirs(os.path.join(self.dir, 'hints'), exist_ok=True)
        os.makedirs(os.path.join(self.dir, 'tmp'), exist_ok=True)
        os.makedirs(os.path.join(self.dir, 'given'), exist_ok=True)
        os.makedirs(os.path.join(self.dir, 'states'), exist_ok=True)
        if a.p9loop:
            os.makedirs(os.path.join(self.dir, 'p9lem'), exist_ok=True)
        import threading
        self.p9_lock = threading.Lock()
        # (--flag-variants, 22 Nov; exp57) variant name -> extra twee flags; twee takes no --flag=value, so such a token
        # is split in two (the option can then go through a shell variable without spaces)
        self.fv = {k.strip(): [y for t in v.split() for y in (t.split('=', 1) if t.startswith('--') else [t])]
                   for k, _, v in (x.partition('=') for x in a.flag_variants.split(';')) if k.strip()}
        self.vix = {}; self.vix_busy = False   # (--variants kp, kd) their lemma indexes, start_vix
        self.gen_lock = threading.Lock(); self.gen_stats = [0, 0, 0.0]   # --gen-model: calls, hints, seconds
        self.p9_uncond = {}
        self.model = None  # (model, vocab, goaldir) of the current round
        self.mvocab = {}   # (--variants mX) vocab path -> vocab
        self.names = [l.strip() for l in open(a.set) if l.strip()]
        self.sig = {}
        self.solved = {}   # name -> (round, time)
        sp = os.path.join(self.dir, 'solved.tsv')
        self.solved_off = 0   # (--sync reads the rows appended after this offset)
        if os.path.exists(sp):
            with open(sp) as f:
                for l in f.readlines():
                    if not l.endswith('\n'):
                        break
                    self.solved_off += len(l.encode())
                    n, r, t = l.split('\t')[:3]
                    self.solved[n] = (int(r), float(t))

    def p9_lemmas(self, name):
        """--p9loop: the hint matchers of this goal's earlier failed runs (TPTP formulas, in
        the order they were derived; the latest run's last)."""
        p = os.path.join(self.dir, 'p9lem', name)
        if not os.path.exists(p):
            return []
        seen, out = set(), []   # (parallel --p9-parallel runs may append the same matcher)
        for l in open(p):
            l = l.rstrip('\n')
            if l not in seen:
                seen.add(l); out.append(l)
        return out

    def p9_collect(self, name, out, path):
        """--p9loop (Veroff's P9loop): keep the hint matchers that a failed run derived, as
        lemmas for this goal's later runs. Matchers are consequences of the problem's axioms
        (and of the lemmas given to the run), so they are sound lemmas for the same problem;
        any with a symbol that is not in the problem (a skolem of a conditional goal) is dropped."""
        syms = set(re.findall(r'\b([a-z][A-Za-z0-9_]*)\s*\(', open(path).read())) | \
            set(re.findall(r'\b([a-z][A-Za-z0-9_]*)\b', open(path).read()))
        old = self.p9_lemmas(name)
        seen = set(old)
        new = []
        for line in out.splitlines():
            if not line.startswith('HINTMATCHER '):
                continue
            m = re.match(r'HINTMATCHER \d+ fof\(lemma, axiom, (.*)\)\.\s*$', line)
            if not m:
                continue
            f = m.group(1)
            if f in seen or not set(re.findall(r'\b([a-z][A-Za-z0-9_]*)\b', f)) <= syms:
                continue
            seen.add(f); new.append(f)
        if new:
            with self.p9_lock, open(os.path.join(self.dir, 'p9lem', name), 'a') as fh:
                fh.writelines(f + '\n' for f in new)
        return len(new)

    def p9_attempt(self, name, rnd):
        if not self.a.cascade:
            return rnd - self.a.start
        p = os.path.join(self.dir, 'p9lem', name + '.attempts')
        return int(open(p).read()) if os.path.exists(p) else 0

    def p9_precedence(self, path, k):
        """Ordering k > 0: a fixed pseudo-random permutation of the problem's function symbols."""
        syms = set()
        for line in open(path):
            m = re.match(r'\s*(?:cnf|fof)\(\s*[^,]+,\s*[^,]+,(.*)', line)
            if m:
                syms |= set(re.findall(r'\b([a-z][A-Za-z0-9_]*)\b', m.group(1)))
        syms = sorted(syms)
        random.Random(1000003 * k + 17).shuffle(syms)
        return syms

    def signature(self, name):
        o = orig_of(name)
        if o not in self.sig:
            self.sig[o] = hintlib.problem_signature(name)
        return self.sig[o]

    def listen_bad_premises(self, x, out, run=None):
        """(--listen) the premises of a listened goal X's proof (USEDAXIOMS of OUT) that X may not use: anything but
        the axioms of X's own problem, lemma_*/true_* lemmas (not a bare lemma_knn_N) and srclem_/skax_ lemmas of a
        named goal. A conditional target's hypotheses (axioms named after its conjecture, e.g. 'goals') are ground facts
        about its Skolem constants and can make new equations provable, so a proof using them is not X's; trust.py
        would take such a name as the problem's own."""
        ua = next((ln.split()[1:] for ln in out.splitlines() if ln.startswith('USEDAXIOMS')), None)
        if ua is None:
            return ['(no USEDAXIOMS)']
        try:
            txt = open(os.path.join(PROB, x + '.p')).read()
        except OSError:
            return ['(no problem file)']
        ax = set(re.findall(r'^(?:fof|cnf)\(\s*([^,\s]+)\s*,\s*axiom\s*,', txt, re.M))
        if run and '__goal_' in run and orig_of(run) != orig_of(x):
            # (26 Nov, --listen-class) a goal of another original with the same axioms: only lemma names that say whose
            # goal they are (lemma_goal_N, translated to the run's original by listen_credit) or name it
            # (6 Dec) and the run's fill lemmas true_N: theorems of the run's original's axioms, which are X's (the same
            # axiom lines); trust.py takes a listen:T row's true_N as T's original's. nil3_26__goal_518 and
            # aK2_eq_aK3_l__goal_560 were proved 9 and 6 times so in CLS71's finals and never credited
            # (6 Dec, climb.py --true-class) xtrue_<k>_<original>: true_k of a named original with the same axioms
            return [u for u in ua if not (u in ax or re.fullmatch(r'lemma_goal_\d+', u) or re.fullmatch(r'x?true_\d+(?:_.+)?', u)
                                          or re.fullmatch(r'(?:lemma_knn_\d+|srclem_\d+|skax_\d+)_.+__goal_\d+', u))]
        return [u for u in ua if not (u in ax or (u.startswith(('lemma_', 'true_', 'xtrue_')) and not re.fullmatch(r'lemma_knn_\d+', u))
                                      or re.match(r'(?:srclem|skax)_\d+_.+__goal_\d+$', u))]

    def listen_credit(self, name, path, cmd, env_, T, out):
        """(25 Nov, climb.py --listen) each listened goal this run proved (a 'SOLVEDGOAL listen_<goal>' line), rerun as a
        real goal: the same problem with that clause renamed lgoal_<goal> (names do not change the search) and the same
        flags with the proof printed, so the rerun stops at that goal's proof. self.listened[name] gets (goal, output)
        for each rerun that printed a proof of it (exp/mgcredit89.py's check, by hand, on lra2aa__goal_427)"""
        got = [l.split()[1][len('listen_'):] for l in out.splitlines() if l.startswith('SOLVEDGOAL listen_')]
        if '--load-state' in cmd:   # (a resumed search cannot be replayed from the problem; run_one adds none there)
            got = []
        if not hasattr(self, 'listened'):
            self.listened = {}
        res = self.listened.setdefault(name, [])
        for x in got:
            if x in getattr(self, 'solved', {}):   # (solved since this run started: no rerun)
                continue
            txt = open(path).read()
            if txt.count(f'cnf(listen_{x},') != 1:
                continue
            p2 = path[:-2] + '.' + x + '.p'
            with open(p2, 'w') as f:
                f.write(txt.replace(f'cnf(listen_{x},', f'cnf(lgoal_{x},'))
            c2 = [p2 if c == path else c for c in cmd if c != '--no-proof']
            while '--dump-state' in c2:   # (never the goal's saved state: the rerun stops at X's proof)
                i_ = c2.index('--dump-state'); del c2[i_:i_ + 2]
            t0 = time.time()
            try:
                o2 = subprocess.run(c2, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env_,
                                    timeout=T * (self.a.wall_factor if '--abstract-time' in self.a.args else 1) + 30
                                    ).stdout.decode('utf8', 'replace')
            except subprocess.TimeoutExpired:
                o2 = ''
            os.unlink(p2)
            i, j = o2.find('GIVEN-BEGIN'), o2.find('GIVEN-END')
            o2 = o2[:i] + o2[j:] if 0 <= i < j else o2
            ok2 = 'HINTS-END' in o2 and f'(lgoal_{x})' in o2
            bad = self.listen_bad_premises(x, o2, name) if ok2 else []
            if bad:   # (e.g. a conditional target's hypotheses, axioms about its own Skolem constants: not X's)
                print(f'  listen: {name} proved {x}; its proof uses {" ".join(bad[:4])}: not credited', flush=True)
                continue
            print(f'  listen: {name} proved {x}; rerun {"printed its proof" if ok2 else "FAILED"} in {time.time() - t0:.0f}s',
                  flush=True)
            if ok2 and orig_of(x) != orig_of(name):
                # (--listen-class) lemma_goal_N is the run's original's goal N: named so for trust.py, the proof and
                # every later reader of X's output
                o2 = re.sub(r'\blemma_goal_(\d+)\b', lambda q: f'lemma_knn_0_{orig_of(name)}__goal_{q.group(1)}', o2)
            if ok2:
                res.append((x, o2))

    def listen_lines(self, name):
        """(--listen K) up to K of NAME's original's unsolved goals of this loop as listened goal clauses
        (hintsel.listen_clauses, as climb.py --listen)"""
        import hintsel, lemmas
        if not hasattr(self, 'orig_names'):
            self.orig_names = collections.defaultdict(list)
            for m in self.names:
                if '__goal_' in m:
                    self.orig_names[lemmas.split(m)[0]].append(m)
        if '__goal_' not in name:
            return []
        uns = [m for m in self.orig_names.get(lemmas.split(name)[0], ()) if m not in self.solved]
        res = hintsel.listen_clauses(name, uns, self.a.listen, self.a.listen_dist)
        if getattr(self.a, 'listen_class', 0):
            # (26 Nov) and up to --listen-class K unsolved goals of the other originals with the same axioms (the same
            # lines, sorted), nearest by goal number: 854 of 1,671 unsolved goals had such siblings
            o = lemmas.split(name)[0]
            cl = self.axiom_class(o)
            oth = [m for o2, ms in self.orig_names.items() if o2 != o and cl and self.axiom_class(o2) == cl
                   for m in ms if m not in self.solved]
            res += hintsel.listen_clauses(name, oth, self.a.listen_class, self.a.listen_dist, start=len(res))
        return res

    def axiom_class(self, o):
        """(--listen-class) original O's axiom key (lemmas.axiom_key of its first goal: the sorted non-conjecture lines;
        '' if unreadable)"""
        import lemmas
        try:
            return lemmas.axiom_key(self.orig_names[o][0])
        except (OSError, IndexError, KeyError):
            return ''

    def output_hints(self, name, out, L=None, G=None):
        """the hints file rows of a proof's output: its lemmas and goal steps (and --aux), canonical, deduplicated
        (run_one; climb.py and loop.py --listen for a listened goal's credit rerun)"""
        if L is None:
            L, G = hintlib.extract_hints(out)
        sig = self.signature(name)
        seen, hs = set(), []
        for l, r in L + G:
            if l == r:
                continue
            k = canon_key(l, r, sig)
            if k[0] == k[1] or k in seen:
                continue
            seen.add(k); hs.append(k)
        if self.a.aux:
            for l, r in hintlib.extract_aux(out):
                k = canon_key(l, r, sig)
                if k[0] == k[1] or k in seen:
                    continue
                seen.add(k); hs.append(k)
        return hs

    def hints_of(self, name):
        p = os.path.join(self.dir, 'hints', name)
        if not os.path.exists(p):
            return []
        return [tuple(l.rstrip('\n').split('\t')) for l in open(p) if '\t' in l]

    def build_pools(self):
        """pool key -> list of (l, r), most frequent first."""
        cnt = collections.defaultdict(collections.Counter)
        self.pool_cnt_u = collections.defaultdict(collections.Counter)
        for n in self.solved:
            key = self.pool_key(n)
            hs = self.hints_of(n)
            for h in hs:
                cnt[key][h] += 1
            self.count_uncond(n, hs)
        self.pool_cnt = cnt
        return {k: [h for h, _ in c.most_common()] for k, c in cnt.items()}

    def count_uncond(self, n, hs):
        """Pool counts from proofs of unconditional goals only (--hint-axioms): a conditional
        goal's hypotheses have skolems that hint generalisation turns into variables, so
        their proofs can carry false 'hints' such as X0 = X1 (runs before twee-e14)."""
        if not self.a.hint_axioms or '__goal_' not in n:
            return
        import lemmas
        f = lemmas.conjecture(n)
        if f and lemmas.unit_eq(f):
            self.pool_cnt_u[self.pool_key(n)].update((l, r) for l, r, *_ in hs)

    def pool_key(self, n):
        return 'all' if self.a.pool == 'all' else orig_of(n)

    def timeout(self, rnd):
        ts = [float(x) for x in str(self.a.timeout).split(',')]
        return ts[min(rnd, len(ts) - 1)]

    def train_model(self, rnd):
        """Train the rule model on all given logs so far; write goal files for the unsolved."""
        a = self.a
        mdir = os.path.join(self.dir, 'models'); os.makedirs(mdir, exist_ok=True)
        m = os.path.join(mdir, 'r%d.txt' % rnd); v = m + '.vocab'
        dirs = [os.path.join(self.dir, 'given')] + (a.given_extra.split(',') if a.given_extra else [])
        t0 = time.time()
        if a.model_fixed:
            m, v = a.model_fixed.split(',')
        else:
          here = os.path.dirname(os.path.abspath(__file__))
          subprocess.run([VENV_PY, os.path.join(here, 'rulemodel.py'),
                        ','.join(dirs), '--all', '--ntest', '0', '--save', m, '--vocab', v,
                        '--negmax', str(a.model_negmax), '--threads', str(a.model_threads)
                       ] + (['--theory'] if a.model_theory else []),
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       env=dict(os.environ, OMP_NUM_THREADS=str(a.model_threads)))
          # binary forest: loads in 0.07 s instead of 0.25 s
          mb = m[:-4] + '.bin'
          subprocess.run([VENV_PY, os.path.join(here, 'lgb2bin.py'), m, mb],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
          if os.path.exists(mb):
              m = mb
        import rulemodel
        rulemodel.THEORY = a.model_theory
        vocab = {}
        for line in open(v):
            c, k = line.rstrip('\n').split('\t'); vocab[k] = int(c)
        gdir = os.path.join(self.dir, 'goals', 'r%d' % rnd); os.makedirs(gdir, exist_ok=True)
        # (21 Nov) each goal's file is written at its first use (goalfile): writing all of them here took 90 s of
        # the main thread before a from-zero run on 51,784 goals could start its first run (45 s on half2)
        self._goal_vocab = vocab
        self.model = (m, v, gdir)
        print(f'  round {rnd}: trained rule model {time.time()-t0:.0f}s', file=sys.stderr, flush=True)

    def goalfile(self, name):
        """The rule model's goal file of NAME in the current round (self.model's directory), written at its first
        use (the same content train_model used to write for every goal at the round's start)."""
        gdir = self.model[2]
        p = os.path.join(gdir, name)
        if not os.path.exists(p):
            import rulemodel, threading
            tmp = f'{p}.{os.getpid()}.{threading.get_ident()}.tmp'
            rulemodel.write_goalfile(name, self._goal_vocab, tmp)
            os.replace(tmp, p)
        return p

    def gen_save(self, name, out, path):
        """--gen-model: the axiom rows and the last --gen-ctx rules of a failed run, in the given
        log format (all labelled 0), for the hints of its next (resumed) level."""
        sig = self.signature(name)
        ax = set(givenlib.key(l, r, sig) for l, r in givenlib.axioms(name, path))
        A, R = [], []
        for idx, x in enumerate(givenlib.parse_given_parents(out)):
            if x is None or x[0] == x[1]:
                continue
            k = givenlib.key(x[0], x[1], sig)
            (A if k in ax else R).append(f'{-1 if k in ax else 0}\t{idx}\t{k[0]}\t{k[1]}\n')
        if not R:
            return
        d = os.path.join(self.dir, 'genctx'); os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, name + '.tmp'), 'w') as f:
            f.writelines(A + R[-self.a.gen_ctx:])
        os.replace(os.path.join(d, name + '.tmp'), os.path.join(d, name))

    def gen_hints(self, name, hints):
        """--gen-model (15 Nov, gen.py): HINTS plus --gen-n equations sampled by the hint
        generator from the goal and the saved context of its previous level."""
        a = self.a
        cp = os.path.join(self.dir, 'genctx', name)
        if not os.path.exists(cp):
            return hints
        cmd = [a.gen_python, os.path.join(HERE, a.gen_script), 'hints', cp, name, '--load', a.gen_model,
               '--n', str(a.gen_n), '--threads', '1', '--ctx', str(a.gen_ctx), '--temp', str(a.gen_temp)]
        t0 = time.time()
        try:
            p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=120)
        except subprocess.TimeoutExpired:
            return hints
        have = {tuple(h[:2]) for h in hints}
        gen = [tuple(l.split('\t')[:2]) for l in p.stdout.decode().splitlines() if l.count('\t') == 1]
        gen = [g for g in gen if g not in have and (g[1], g[0]) not in have]
        with self.gen_lock:
            self.gen_stats[0] += 1; self.gen_stats[1] += len(gen); self.gen_stats[2] += time.time() - t0
            if self.gen_stats[0] % 20 == 1:
                c, h, sec = self.gen_stats
                print(f'  --gen-model: {c} calls, {h / c:.0f} new hints and {sec / c:.1f}s per call', flush=True)
        return list(hints) + gen

    def gen_cuts_problem(self, name, path, tag, hints):
        """--gen-cuts K (15 Nov; Chvalovsky-Suda-Urban IWIL 2026: generated lemmas as cuts, accepted
        when the prover proves them): the generator samples --gen-n equations from the goal and the
        saved context of its previous level; the K most often sampled (not variants of the goal) go
        as negated conjectures into one twee --multi-goal run of --gen-cut-time abstract s on the
        goal's axioms and lemmas; those proved after at least --gen-cut-min considered critical
        pairs are added to the goal's problem as axioms. Returns the problem's path."""
        a = self.a
        cp = os.path.join(self.dir, 'genctx', name)
        if not os.path.exists(cp):
            return path
        t0 = time.time()
        cmd = [a.gen_python, os.path.join(HERE, a.gen_script), 'hints', cp, name, '--load', a.gen_model,
               '--n', str(a.gen_n), '--threads', '1', '--ctx', str(a.gen_ctx), '--temp', str(a.gen_temp), '--counts', '1']
        try:
            p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=300)
        except subprocess.TimeoutExpired:
            return path
        def canon(l, r):   # variant key, both orientations
            def key(x):
                ren = {}
                return re.sub(r'\bX\d+\b', lambda m: ren.setdefault(m.group(0), f'V{len(ren)}'), x)
            return min(key(l + '=' + r), key(r + '=' + l))
        import hintsel
        try:
            goal = {canon(l, r) for _, l, r in hintsel.goal_lits(name)}
        except Exception:
            goal = set()
        cands = []
        for line in p.stdout.decode().splitlines():
            w = line.split('\t')
            if len(w) >= 2 and canon(w[0], w[1]) not in goal:
                cands.append((w[0], w[1]))
            if len(cands) >= a.gen_cuts:
                break
        if not cands:
            return path
        base = [l for l in open(path) if l.startswith(('cnf(', 'fof(')) and 'conjecture' not in l]
        if a.gen_cut_sep:
            proved = self.prove_cuts_sep(name, base, cands, tag, hints)
            return self.add_cuts(name, path, tag, cands, proved, t0)
        neg = []
        for i, (l, r) in enumerate(cands):
            sk = lambda s, i=i: re.sub(r'\bX(\d+)\b', lambda m: f'sk_c{i}_{m.group(1)}', s)
            neg.append(f'cnf(cand_{i},negated_conjecture,{sk(l)} != {sk(r)}).\n')
        mpath = os.path.join(self.dir, 'tmp', tag + '.cuts.p')
        with open(mpath, 'w') as f:
            f.writelines(base + neg)
        mcmd = [a.twee, mpath, '--max-time', str(a.gen_cut_time), '--no-colour', '--quiet', '--no-proof',
                '--multi-goal'] + [x for x in a.args.split()]
        if hints:
            hpath = os.path.join(self.dir, 'tmp', tag + '.cuts.hints')
            with open(hpath, 'w') as f:
                for h in hints:
                    f.write('\t'.join(h) + '\n')
            mcmd += ['--hints-file', hpath]
        if self.model:
            m, v, gdir = self.model
            mcmd += ['--rule-model', m, '--rule-vocab', v, '--rule-goal', self.goalfile(name)] + a.model_args.split()
        try:
            q = subprocess.run(mcmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               timeout=a.gen_cut_time * (a.wall_factor if '--abstract-time' in a.args else 1) + 30)
            out = q.stdout.decode('utf8', 'replace')
        except subprocess.TimeoutExpired as e:
            out = (e.stdout or b'').decode('utf8', 'replace')
        if not os.environ.get('LOOP_KEEP_TMP'):
            for x in (mpath, os.path.join(self.dir, 'tmp', tag + '.cuts.hints')):
                if os.path.exists(x):
                    os.unlink(x)
        proved = []
        for line in out.splitlines():
            if line.startswith('SOLVEDGOAL cand_'):
                w = line.split()
                i = int(w[1][5:]); c = int(w[2].split('=')[1])
                if c >= a.gen_cut_min:
                    proved.append(i)
        return self.add_cuts(name, path, tag, cands, proved, t0)

    def prove_cuts_sep(self, name, base, cands, tag, hints):
        """--gen-cut-sep: each cut in its own run of --gen-cut-time, with the kNN lemmas of its own
        statement (in place of the goal's) and the rule model's goal block of the cut: twee's
        completion barely depends on the goal, so a cut proved in a shared run of the goal's own
        problem is mostly already in the goal's state (oracle test, 15 Nov); goal-relative
        guidance is what can make a cut's search differ."""
        a = self.a
        import lemmas
        keep = [l for l in base if not l.startswith('fof(lemma_knn_')]
        hpath = None
        if hints:
            hpath = os.path.join(self.dir, 'tmp', tag + '.cuts.hints')
            with open(hpath, 'w') as f:
                for h in hints:
                    f.write('\t'.join(h) + '\n')
        proved = []
        for i, (l, r) in enumerate(cands):
            txt = list(keep)
            if a.lemma_knn and getattr(self, 'lemma_index', None) is not None:
                o = orig_of(name)
                have = set(re.findall(r'fof\(lemma_goal_(\d+),', ''.join(keep)))
                for j, x in enumerate(self.lemma_index.select(name, a.lemma_knn, exclude={f'{o}__goal_{g}' for g in have},
                                                              eq=(l, r))):
                    txt.append(f'fof(lemma_knn_{j}_{x},axiom,{lemmas.lemma_form(x)}).\n')
            sk = lambda s: re.sub(r'\bX(\d+)\b', lambda m: f'sk_c_{m.group(1)}', s)
            txt.append(f'cnf(cand_{i},negated_conjecture,{sk(l)} != {sk(r)}).\n')
            mpath = os.path.join(self.dir, 'tmp', f'{tag}.cut{i}.p')
            with open(mpath, 'w') as f:
                f.writelines(txt)
            mcmd = [a.twee, mpath, '--max-time', str(a.gen_cut_time), '--no-colour', '--quiet', '--no-proof',
                    '--multi-goal'] + a.args.split()
            if hpath:
                mcmd += ['--hints-file', hpath]
            if self.model:
                m, v, gdir = self.model
                import rulemodel
                vocab = getattr(self, '_rm_vocab', None)
                if vocab is None:
                    vocab = self._rm_vocab = {k: int(c) for c, k in (x.rstrip('\n').split('\t') for x in open(v))}
                gpath = mpath + '.goal'
                rulemodel.write_goalfile(name, vocab, gpath, lits=[(True, l, r)])
                mcmd += ['--rule-model', m, '--rule-vocab', v, '--rule-goal', gpath] + a.model_args.split()
            try:
                q = subprocess.run(mcmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   timeout=a.gen_cut_time * (a.wall_factor if '--abstract-time' in a.args else 1) + 30)
                out = q.stdout.decode('utf8', 'replace')
            except subprocess.TimeoutExpired as e:
                out = (e.stdout or b'').decode('utf8', 'replace')
            for line in out.splitlines():
                if line.startswith('SOLVEDGOAL cand_') and int(line.split()[2].split('=')[1]) >= a.gen_cut_min:
                    proved.append(i)
            if not os.environ.get('LOOP_KEEP_TMP'):
                for x in (mpath, mpath + '.goal'):
                    if os.path.exists(x):
                        os.unlink(x)
        if hpath and not os.environ.get('LOOP_KEEP_TMP'):
            os.unlink(hpath)
        return proved

    def add_cuts(self, name, path, tag, cands, proved, t0):
        a = self.a
        with self.gen_lock:
            st = self.gen_stats; st[0] += 1; st[1] += len(proved); st[2] += time.time() - t0
            if st[0] % 10 == 1:
                print(f'  --gen-cuts: {st[0]} goals, {st[1] / st[0]:.1f} cuts proved of {a.gen_cuts} per goal, '
                      f'{st[2] / st[0]:.1f}s per goal', flush=True)
        d = os.path.join(self.dir, 'cuts'); os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, name), 'a') as f:
            f.write(''.join(f'{cands[i][0]}\t{cands[i][1]}\n' for i in proved) + '--\n')
        if not proved:
            return path
        cpath = os.path.join(self.dir, 'tmp', tag + '.cut.p')
        with open(cpath, 'w') as f:
            f.writelines(open(path).readlines() + [f'cnf(cut_{j},axiom,{cands[i][0]} = {cands[i][1]}).\n'
                                                   for j, i in enumerate(proved)])
        return cpath

    def ab_arm(self, name):
        """(19 Nov, exp25) --ab-args: the half of the goals (by a hash of the name) whose deep runs get the extra
        arguments"""
        import zlib
        return bool(self.a.ab_args) and zlib.crc32(name.encode()) & 1 == 1

    def proof_job(self, name, tag, cmd, env_):
        """(20 Nov 15:03; the user: search with --no-proof, then rerun a proved run with the proof printed, and keep
        the proofs) queue a proved run for exp/proofq.py: DIR/proofq/<job>/job.json holds the run's command without
        --no-proof and --dump-state, with every file it reads (the problem with its lemma axioms, the hints, a loaded
        state, the rule model and goal file) hard-linked into the job dir, since the loop deletes or replaces them
        before the rerun. The proof goes to DIR/proofs/<name> (and to the live destination's proofs/, if any)."""
        import shutil, threading
        jd = os.path.join(self.dir, 'proofq', f'{tag}.{os.getpid()}.{threading.get_ident()}.{time.time_ns()}')
        tmp = jd + '.tmp'
        os.makedirs(tmp)
        c, files, i = [cmd[0]], [], 1
        while i < len(cmd):
            x = cmd[i]
            if x == '--no-proof':
                i += 1; continue
            if x == '--dump-state':
                i += 2; continue
            if not x.startswith('-') and os.path.isfile(x) and not os.path.abspath(x).startswith(PROB + '/'):
                f = f'{len(files)}_{os.path.basename(x)}'
                try:
                    os.link(x, os.path.join(tmp, f))
                except OSError:
                    shutil.copy2(x, os.path.join(tmp, f))
                files.append(f); x = os.path.join(jd, f)
            c.append(x); i += 1
        env = (env_ or os.environ)
        job = {'name': name, 'cmd': c, 'files': files, 'TWEE_PG_ARGS': env.get('TWEE_PG_ARGS'),
               'dir': os.path.abspath(self.dir), 'dst': getattr(self, 'proof_dst', None), 'time': time.time()}
        with open(os.path.join(tmp, 'job.json'), 'w') as fh:
            json.dump(job, fh)
        os.rename(tmp, jd)

    def proof_write(self, name, out):
        """(22 Nov 00:55, --proof-in-search; notes/2026-11-21-proof-cost.md) a proved run that printed its proof: cut
        it as exp/proofq.py does, from 'The conjecture is true! Here is a proof.' to the RESULT line, into
        DIR/proofs/<name> (and the live destination's proofs/, if any), through a temp file and a rename."""
        import threading
        B, E = 'The conjecture is true! Here is a proof.', 'RESULT: Theorem (the conjecture is true).'
        i = out.find(B); j = out.find(E, i)
        if not 0 <= i < j:
            return False
        text = out[i:j + len(E)] + '\n'
        for d in [self.dir] + ([self.proof_dst] if getattr(self, 'proof_dst', None) else []):
            pd = os.path.join(d, 'proofs')
            os.makedirs(pd, exist_ok=True)
            tmp = os.path.join(pd, f'.{name}.{os.getpid()}.{threading.get_ident()}')
            with open(tmp, 'w') as f:
                f.write(text)
            os.rename(tmp, os.path.join(pd, name))
        return True

    def run_one(self, name, hints, rnd, budget=None, resume=None, max_cpu=None, variant=0, var=None):
        """One twee run. BUDGET (default: the round's timeout), RESUME (default --resume)
        and MAX_CPU (replaces --max-cpu in --args) are for --cascade. VARIANT: which of the
        --p9-parallel runs of this goal in this round (Bigloop). VAR: a --variants level's change."""
        if var == 'p9':
            return self.run_p9(name, hints)
        a = self.a
        tag = name + (f'.v{variant}' if variant else '')   # tmp file names
        # (23 Nov, --variants pl[kN][sM]) a plain run: no hints, no rule model, no PG, only the lemma axioms (kN kNN
        # and sM sibling lemmas, as kNsM). Plain 5 s runs proved goals production's hinted members never did
        # (notes/2026-11-23-conditional.md: COND1, the step bed's KNN100, PLN1)
        plain_ = bool(var) and var.startswith('pl')
        if plain_:
            hints = []
        var_ = var[2:] if plain_ else var
        # (23 Nov, exp73) skkNsM: sk's climb hints and fill lemmas with N kNN and M sibling lemmas (exp67: on frozen heads
        # the climber with 30 siblings and 400 kNN proved 7, with 6 and 30 proved 2, at the same CPU)
        sk_ = bool(var) and re.fullmatch(r'sk(k\d+)?(s\d+)?', var) is not None
        if sk_:
            var_ = var[2:]
        # (23 Nov, --variants plr[kN][sM], --lemma-ranker MODEL) the kNN lemmas re-ranked by exp/lemmarank.py's model
        # (notes/2026-11-23-lemma-ranker.md: the similarity list's top 2,000, features of goal and candidate)
        # (23 Nov, --variants rkN[sM]) a hinted run whose N kNN lemmas come from the ranker: a member of its own beside
        # kN, so the explore machinery measures it (rk30@0: L0's run with the ranked 30)
        learned_ = (plain_ and var_.startswith('r')) or bool(var and re.fullmatch(r'rk\d+(s\d+)?', var))
        if learned_:
            var_ = var_[1:]
        T = budget if budget is not None else self.timeout(rnd)
        resume = a.resume if resume is None else resume
        path = os.path.join(PROB, name + '.p')
        if (a.lemmas or a.lemma_knn) and rnd > 0 and self.lemma_src:
            import lemmas
            if a.lemma_knn:
                # (19 Nov) lemma-set variants: kN takes N kNN lemmas (k60: 60), kp and kd the selections by use
                # counts and by proof dependencies (start_vix), which the 16 Nov tests found complementary to plain
                # similarity (notes/2026-11-16-knn-lemma-count.md: 6, 7 and 5 of 150, 10 distinct)
                # (19 Nov 09:30) kNsM: N kNN lemmas and M sibling lemmas (either part may be left out: k100, s12)
                ix_ = self.vix.get(var, self.lemma_index) if var in ('kp', 'kd') else self.lemma_index
                if learned_ and 'plr' in self.vix:
                    ix_ = self.vix['plr']
                elif a.lemma_ranker_all and var not in ('kp', 'kd') and 'plra' in self.vix:
                    # (23 Nov, --lemma-ranker-all) every other run's kNN lemmas from the ranker too
                    ix_ = self.vix['plra']
                m_ = re.fullmatch(r'(?:k(\d+))?(?:s(\d+))?', var_ or '') if var not in ('kp', 'kd') else None
                kn_ = int(m_.group(1)) if m_ and m_.group(1) else a.lemma_knn
                sm_ = int(m_.group(2)) if m_ and m_.group(2) else a.lemmas
                txt, nl = lemmas.lemma_problem_knn(name, self.lemma_src, sm_, ix_, kn_, a.lemma_after)
            else:
                txt, nl = lemmas.lemma_problem(name, self.lemma_src, a.lemmas, a.lemma_after)
            if nl:
                path = os.path.join(self.dir, 'tmp', tag + '.p')
                with open(path, 'w') as f:
                    f.write(txt)
        if a.lemma_fold and rnd > 0:
            # (unfold.py) folded instances of the lemma axioms: where a lemma subterm unifies with a
            # definition's body, the lemma under the unifier, folded (twee reaches these critical
            # pairs of a lemma with a definition rule late or never; goal 212 of aK2_eq_aK3_r)
            import unfold
            txt = open(path).read()
            add = unfold.lemma_fold_text(txt, limit=a.lemma_fold)
            if add:
                path = os.path.join(self.dir, 'tmp', tag + '.f.p')
                with open(path, 'w') as f:
                    f.write(txt.rstrip('\n') + '\n' + add)
        if a.hint_axioms and rnd > 0:
            # the K most frequent pool hints that come from at least F sibling proofs, as axioms
            # (pool hints are skolem-free consequences of the axioms and proven lemmas: sound)
            k, fmin = (int(x) for x in a.hint_axioms.split(':'))
            cnt = self.pool_cnt_u.get(self.pool_key(name), collections.Counter())
            ax = [h for h, c in cnt.most_common() if c >= fmin][:k]
            if ax:
                txt = open(path).read().rstrip('\n') + '\n' + ''.join(
                    f'cnf(hint_axiom_{i}, axiom, {l} = {r}).\n' for i, (l, r) in enumerate(ax))
                path = os.path.join(self.dir, 'tmp', tag + '.p')
                with open(path, 'w') as f:
                    f.write(txt)
        orig_path = os.path.join(PROB, name + '.p')
        p9 = self.p9_lemmas(name) if a.p9loop else []
        if a.p9loop and a.p9_share and '__goal_' in name:
            # Bigloop-style sharing between siblings: matchers of the failed runs of goals at most
            # P9_SHARE places away. Only from unconditional goals (a universally quantified unit
            # equation): twee never infers from their negated goal, so their matchers are theorems
            # of the shared axioms and proven lemmas. (A conditional goal's hypotheses are axioms
            # of its run, so its matchers can depend on them.) The goal's own matchers come last,
            # so --p9-max keeps them first.
            import lemmas
            o, k = lemmas.split(name)
            seen, extra = set(p9), []
            for dd in range(1, a.p9_share + 1):
                for j in (k - dd, k + dd):
                    m = f'{o}__goal_{j}'
                    if m not in self.p9_uncond:
                        try:
                            self.p9_uncond[m] = lemmas.unit_eq(lemmas.conjecture(m) or '~')
                        except OSError:
                            self.p9_uncond[m] = False
                    if self.p9_uncond[m]:
                        for f in self.p9_lemmas(m):
                            if f not in seen:
                                seen.add(f); extra.append(f)
            p9 = extra + p9
        if a.p9_max and len(p9) > a.p9_max:
            p9 = p9[-a.p9_max:]   # the most recently derived
        if p9:
            txt = open(path).read().rstrip('\n') + '\n' + ''.join(
                f'fof(p9lemma_{i}, axiom, {f}).\n' for i, f in enumerate(p9))
            path = os.path.join(self.dir, 'tmp', tag + '.p')
            with open(path, 'w') as f:
                f.write(txt)
        go = getattr(self, 'goal_override', {}).get(name)
        if go:
            # (climb.py --updown) a weakened goal: an instance of the conjecture in its place
            txt = ''.join(x for x in open(path) if not x.startswith('fof(goals,conjecture,')) + \
                f'fof(goals,conjecture,{go}).\n'
            path = os.path.join(self.dir, 'tmp', tag + '.w.p')
            with open(path, 'w') as f:
                f.write(txt)
        extra = getattr(self, 'extra_axioms', {}).get(name)
        if sk_:
            # (19 Nov 18:30, --variants sk) also the original's fill lemmas (climb.py's true.tsv: gaps of sketch proofs
            # proved from the real axioms) as lemma axioms; sound, as the climber's own later runs use them
            extra = (extra or []) + self.fill_lemmas(orig_of(name))
        if extra:
            # (climb.py) assumed statements: extra axioms (label, TPTP formula) of this run
            txt = open(path).read().rstrip('\n') + '\n' + ''.join(
                f'fof({lab}, axiom, {f}).\n' for lab, f in extra)
            path = os.path.join(self.dir, 'tmp', tag + '.p')
            with open(path, 'w') as f:
                f.write(txt)
        lg = getattr(self, 'listen_goals', {}).get(name)
        if lg is None and a.listen and var not in ('p9', 'unf') and not a.unfold and not (
                resume and resume not in ('fresh', 'nosave')
                and os.path.exists(os.path.join(self.dir, 'states', name + '.bin'))):
            lg = self.listen_lines(name)   # (--listen; a resumed search could not be replayed by the credit rerun)
        if lg:
            # (25 Nov, exp89; climb.py --listen) listened goals: unsolved siblings as negated conjectures named
            # listen_<goal>; twee-e61l reports SOLVEDGOAL for each and never counts one as this run's proof
            txt = open(path).read().rstrip('\n') + '\n' + ''.join(lg)
            path = os.path.join(self.dir, 'tmp', tag + '.l.p')
            with open(path, 'w') as f:
                f.write(txt)
        if a.unfold or var == 'unf':
            # (unfold.py) the definitions substituted away: twee's KBO folds them, Prover9 unfolds;
            # some stalled goals are a rewrite step apart once unfolded. Hints are unfolded with the
            # problem's definitions (proofs of unfolded runs give unfolded hints; folded runs
            # normalise them back with the definition rules).
            import unfold
            txt, defs = unfold.unfold_text(open(path).read(),
                                           only=None if var == 'unf' or a.unfold == 'all' else set(a.unfold.split(',')))
            path = os.path.join(self.dir, 'tmp', tag + '.u.p')
            with open(path, 'w') as f:
                f.write(txt)
            if hints and defs:
                # (18 Nov 20:30) unfolded hints memoised per definition set: unfold_eq is ~0.25 ms a hint, 5-6 s for a
                # 20-30k pool, and the worker threads did it under the GIL (ul51: 1-3 of 16 workers in twee). Goals of
                # one original share their definitions and most of their pool.
                C_ = _UNF_CACHE.setdefault(repr(sorted(defs.items())), {})
                if len(C_) > 400000:
                    C_.clear()
                def uf_(x, C_=C_, defs=defs):
                    y = C_.get(x)
                    if y is None:
                        y = C_[x] = unfold.unfold_eq(x, defs)
                    return y
                hints = [(uf_(h[0]), uf_(h[1])) + tuple(h[2:]) for h in hints]
        if a.gen_model and resume is True:
            if a.gen_cuts:
                path = self.gen_cuts_problem(name, path, tag, hints)
            else:
                hints = self.gen_hints(name, hints)
        args = a.args.split()
        if max_cpu is not None:
            args = [x for i, x in enumerate(args) if x != '--max-cpu' and (i == 0 or args[i - 1] != '--max-cpu')]
            args += ['--max-cpu', str(max_cpu)]
        cmd = [a.twee, path, '--max-time', str(T), '--no-colour', '--quiet'] + \
              ([] if a.proof_in_search else ['--no-proof']) + ['--print-hints', '--print-given'] + args
        if a.p9loop:
            cmd += ['--print-hint-matchers']
        if a.gen_model:   # (twee-e39) the given rules of a failed run, for gen_save
            cmd += ['--print-given-unsolved']
        cap = name in getattr(self, 'capture_given', ())
        if (cap or a.given_scan or a.given_keep) and not a.gen_model:   # (climb.py) the final run's given rules, also
            cmd += ['--print-given-unsolved']             # when it fails; (--given-scan, --given-keep) every failed run's
        k = 0
        if a.p9_orders > 1:
            # P9loop's term orderings: attempt k of a goal (rounds from --start, or the number of
            # its earlier p9 attempts) uses ordering k mod N; ordering 0 is twee's default
            # (Bigloop, --p9-parallel P: the P runs of a round take orderings attempt*P .. attempt*P+P-1)
            k = (self.p9_attempt(name, rnd) * max(1, a.p9_parallel) + variant + a.p9_order_offset) % a.p9_orders
            if k:
                cmd += ['--precedence', ','.join(self.p9_precedence(orig_path, k))]
        if self.model and var != 'nom' and not plain_:
            m, v, gdir = self.model
            mm_ = re.fullmatch(r'm(\w+)', var or '')
            if mm_:
                # (19 Nov 10:20, --variants mX) another rule model, rmX.bin/.vocab beside the loop's model: rm4b (4 times
                # rm4's trees: +9 -7 against rm4 at 8 s, 2f) and rm7t (retrained with the loop's proofs, 2u) were dropped
                # on count
                m = os.path.join(os.path.dirname(m), 'rm' + mm_.group(1) + '.bin'); v = m[:-4] + '.vocab'
                # its own goal file: goal features are coded by the model's vocab (a non-theory model's vocab has no
                # 'g:T' columns, so the theory block is left out by the lookup)
                gp_ = os.path.join(gdir + '_' + mm_.group(1), name)
                if not os.path.exists(gp_):
                    import rulemodel
                    voc_ = self.mvocab.get(v)
                    if voc_ is None:
                        voc_ = {}
                        for line in open(v):
                            c_, k_ = line.rstrip('\n').split('\t'); voc_[k_] = int(c_)
                        self.mvocab[v] = voc_
                    os.makedirs(os.path.dirname(gp_), exist_ok=True)
                    rulemodel.write_goalfile(name, voc_, gp_ + '.' + tag)
                    os.replace(gp_ + '.' + tag, gp_)
            else:
                gp_ = self.goalfile(name)
            ma = a.model_args.split()
            if var == 'r2':   # (--variants r2) rule-model threshold 0.2
                i_ = ma.index('--rule-threshold'); ma[i_ + 1] = '0.2'
            cmd += ['--rule-model', m, '--rule-vocab', v, '--rule-goal', gp_] + ma
        if hints and a.stall:
            cmd += ['--eqhint-stall', str(a.stall)]
        if var == 'pw':
            cmd += ['--eqhint-watch', str(a.pw_factor)]
        if var in self.fv:
            cmd += self.fv[var]   # (--flag-variants)
        if var == 'sub':
            cmd += ['--eqhint-subsume']
        elif var == 'sj':
            cmd += ['--set-join']
        if (a.cascade and budget is not None and budget > float(a.cascade.split(',')[0]) and var != 'p9'
                and self.ab_arm(name)):
            cmd += a.ab_args.split()   # (--ab-args: this goal's deep runs are in the B arm)
        # (15 Dec, exp115) a caller's per-goal extra twee args (climb.py --final-args-ab sets lp.name_args[name])
        cmd += getattr(self, 'name_args', {}).get(name, [])
        spath = os.path.join(self.dir, 'states', name + '.bin')
        if resume:   # True: continue the saved state; 'fresh': start over but save (replaces the old state);
            # 'nosave': start over and keep no state (an older one is removed: it is of an older context)
            if resume not in ('fresh', 'nosave') and os.path.exists(spath):
                cmd += ['--load-state', spath]
            if resume != 'nosave':
                cmd += ['--dump-state', spath + '.tmp']
        if hints:
            hpath = os.path.join(self.dir, 'tmp', tag + '.hints')
            with open(hpath, 'w') as f:
                for h in hints:
                    f.write('\t'.join(h) + '\n')
            cmd += ['--hints-file', hpath]
        if os.environ.get('LOOP_PRINT_CMD'):
            print('CMD', ' '.join(cmd), file=sys.stderr, flush=True)
        t0 = time.time()
        try:
            env_ = None
            if var in ('nopg', 'nom') or plain_:
                # (--variants nopg/nom) no parental guidance: none in the arguments, and none from the twee-pg wrapper's
                # TWEE_PG_ARGS (production's binary appends them); nom has no model, so PG would be idle anyway
                import re as re_
                env_ = dict(os.environ, TWEE_PG_ARGS=re_.sub(r'--pg-threshold\s+\S+', '', os.environ.get('TWEE_PG_ARGS', '')))
                i_ = [k for k, x in enumerate(cmd) if x == '--pg-threshold']
                for k in reversed(i_):
                    del cmd[k:k + 2]
            p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env_,
                               timeout=T * (a.wall_factor if "--abstract-time" in self.a.args else 1) + 30)
            out = p.stdout.decode('utf8', 'replace')
        except subprocess.TimeoutExpired as e:
            out = (e.stdout or b'').decode('utf8', 'replace') + '\nKILLED\n'
        dt = time.time() - t0
        if a.keep_out:
            od = os.path.join(self.dir, 'r%d' % rnd, 'out'); os.makedirs(od, exist_ok=True)
            i, j = out.find('GIVEN-BEGIN'), out.find('GIVEN-END')
            with open(os.path.join(od, tag), 'w') as f:
                f.write(out[:i] + out[j:] if 0 <= i < j else out)  # without the given rules
        # (23 Nov) proof_name: another file name for this goal's proof; climb.py sets <goal>.<run tag>, so a climb's
        # sketch runs (unproved goals as axioms) and its final run each keep their own proof, none overwrites another
        pn = getattr(self, 'proof_name', {}).get(name, name)
        if a.keep_proofs and 'HINTS-END' in out and 'Here is a proof' not in out:
            try:   # (20 Nov 15:03, user) the proof, by a rerun with it printed (exp/proofq.py)
                self.proof_job(pn, tag, cmd, env_)
            except Exception as e_:   # (must not cost the run)
                print(f'  keep-proofs: {name} error {e_!r}', flush=True)
        elif a.keep_proofs and 'HINTS-END' in out:
            try:   # (--proof-in-search) the run printed its proof: keep it, no rerun
                if not self.proof_write(pn, out):
                    self.proof_job(pn, tag, cmd, env_)
            except Exception as e_:
                print(f'  keep-proofs: {name} error {e_!r}', flush=True)
        if lg:
            try:   # (before the hints file goes: the reruns need it)
                self.listen_credit(name, path, cmd, env_, T, out)
            except Exception as e_:   # (must not cost the run)
                print(f'  listen: {name} error {e_!r}', flush=True)
        if hints and not os.environ.get('LOOP_KEEP_TMP'):
            try:
                os.unlink(hpath)
            except FileNotFoundError:
                pass
        if cap:
            sig_ = self.signature(name)   # (in the hints' canonical form)
            self.captured[name] = [canon_key(x[0], x[1], sig_) for x in givenlib.parse_given_parents(out)
                                   if x and x[0] != x[1]]
        ok = 'HINTS-END' in out
        if not ok and a.given_scan and var not in ('p9',):
            try:
                self.given_scan(name, out, tag)
            except Exception as e_:   # (a scan error must not cost the run)
                print(f'  given-scan: {name} error {e_!r}', flush=True)
        if not ok and a.given_keep and var not in ('p9',):
            try:
                self.given_keep(name, out)
            except Exception as e_:
                print(f'  given-keep: {name} error {e_!r}', flush=True)
        if ok and getattr(self, 'chains', None) is not None:
            self.chains.add_record(name, out)   # (--chain-level: the new proof's lemma record)
        if ok and hasattr(self, 'used'):
            # (climb.py) the axiom and lemma names the proof uses
            for line in out.splitlines():
                if line.startswith('USEDAXIOMS'):
                    self.used[tag] = set(line.split()[1:])
            self.assumed[tag] = hintlib.extract_assumed(out)
        heap = 'Heap exhausted' in out   # (twee's default heap limit, -M6g, or +RTS -M in --args)
        if heap and resume and os.path.exists(spath):
            # a resumed state that ran out of heap (seen: a saved state plus one new lemma axiom
            # exploding) would do it again at the next level, so the goal starts over
            os.unlink(spath)
        if a.gen_model and not ok:
            self.gen_save(name, out, path)
        if a.p9loop and not ok:
            nnew = self.p9_collect(name, out, orig_path)
            out += f'\nP9LEMMAS used={len(p9)} new={nnew}\n'
        if a.p9loop and a.cascade:   # the goal's attempt count (its next ordering)
            with self.p9_lock:
                ap = os.path.join(self.dir, 'p9lem', name + '.attempts')
                n0 = int(open(ap).read()) if os.path.exists(ap) else 0
                with open(ap, 'w') as fh:
                    fh.write(str(n0 + 1))
        if var and ok and os.path.exists(spath):
            os.unlink(spath)   # (a variant level proved it: the chain run's state is not needed)
        if resume:
            if ok or resume == 'nosave':
                for p in (spath, spath + '.tmp'):
                    if os.path.exists(p):
                        os.unlink(p)
            elif os.path.exists(spath + '.tmp'):
                os.replace(spath + '.tmp', spath)
        stats = ''
        for line in out.splitlines():
            if line.startswith('HINTSTATS'):
                stats = line
        if heap:
            stats += ' HEAP'
        if a.p9loop:
            stats += f' P9 used={len(p9)}' + (f' new={nnew}' if not ok else '') + \
                (f' v={variant} ord={k}' if a.p9_orders > 1 else '')
        res = None
        if ok:
            L, G = hintlib.extract_hints(out)
            sig = self.signature(name)
            hs = self.output_hints(name, out, L, G)
            ax = set(givenlib.key(l, r, sig) for l, r in givenlib.axioms(name, path))
            pos = set(givenlib.key(l, r, sig) for l, r in L + G + hintlib.extract_hyp(out))
            rows = []
            for idx, x in enumerate(givenlib.parse_given_parents(out)):
                if x is None or x[0] == x[1]:
                    continue
                l, r, p1, p2 = x
                k = givenlib.key(l, r, sig)
                lab = -1 if k in ax else (1 if k in pos else 0)
                rows.append(f'{lab}\t{idx}\t{k[0]}\t{k[1]}\t{p1}\t{p2}\n')
            gp = os.path.join(self.dir, 'given', name)
            npos = sum(1 for x in rows if x[0] == '1')
            old = -1
            if os.path.exists(gp):   # solved before (--rerun-solved): keep the shorter proof's log
                old = sum(1 for x in open(gp) if x[0] == '1')
            if old < 0 or npos < old:
                with open(gp, 'w') as gf:
                    gf.writelines(rows)
            res = hs
        if path.startswith(os.path.join(self.dir, 'tmp')) and not os.environ.get('LOOP_KEEP_TMP'):
            os.unlink(path)
        return name, ok, dt, stats, res

    def given_keep(self, name, out):
        """(--given-keep DIR, 20 Nov 11:40; notes/2026-11-20-step-join.md) a failed unit-goal run's given rules, in the
        hints' canonical form, to DIR/NAME ('lhs<TAB>rhs' lines, the latest failed run's): consequences of that run's
        axioms and lemmas, for exp/joincheck.py --own-given (cross-run joining with other proofs' steps)"""
        import lemmas
        try:
            if not lemmas.unit_eq(lemmas.conjecture(name) or '~'):
                return
        except OSError:
            return
        sig = self.signature(name)
        ks = []
        for x in givenlib.parse_given_parents(out):
            if x and x[0] != x[1]:
                ks.append(givenlib.key(x[0], x[1], sig))
        if not ks:
            return
        os.makedirs(self.a.given_keep, exist_ok=True)
        p = os.path.join(self.a.given_keep, name)
        with open(p + '.tmp', 'w') as f:
            f.writelines(f'{l}\t{r}\n' for l, r in ks)
        os.replace(p + '.tmp', p)

    def given_scan(self, name, out, tag):
        """(--given-scan DIR, 20 Nov; exp38, notes/2026-11-20-given-transfer.md) a failed run's given rules against the
        unsolved unit goals: a rule that is a variant of a goal (of an original with the same or more axioms) proves
        it, as a consequence of this run's axioms and proven lemmas. On a hit the run's rule log goes to
        DIR/<stamp>/given/NAME (the given-log format) and a row to DIR/hits.tsv in givenmatch.py's format, which
        givenmatch.py live runs. Runs on conditional goals are skipped (their hypotheses are axioms)."""
        import threading, lemmas, hintsel
        a = self.a
        if not hasattr(self, '_gs_lock'):
            self._gs_lock = threading.Lock(); self._gs_t = 0.0; self._gs_want = {}; self._gs_unit = {}; self._gs_ax = {}
        def axs(n):
            o = orig_of(n)
            if o not in self._gs_ax:
                self._gs_ax[o] = lemmas.axiom_set(n)
            return self._gs_ax[o]
        if name not in self._gs_unit:
            try:
                self._gs_unit[name] = bool(lemmas.unit_eq(lemmas.conjecture(name) or '~'))
            except OSError:
                self._gs_unit[name] = False
        if not self._gs_unit[name]:
            return
        with self._gs_lock:
            if time.time() - self._gs_t > 600:   # (the targets: rebuilt every 10 minutes)
                want = {}
                for g in self.names:
                    if g in self.solved:
                        continue
                    try:
                        lits = hintsel.goal_lits(g)
                    except Exception:
                        continue
                    if len(lits) == 1 and lits[0][0]:
                        sg = self.signature(g)
                        for k in (givenlib.key(lits[0][1], lits[0][2], sg), givenlib.key(lits[0][2], lits[0][1], sg)):
                            want.setdefault(k, set()).add(g)
                # (a prefilter: the rule without variables and spaces, one regex pass, before the full key)
                self._gs_skel = {_GS_SKEL.sub('', k[0]) + '=' + _GS_SKEL.sub('', k[1]) for k in want}
                self._gs_want = want; self._gs_t = time.time()
            want = self._gs_want; skel = self._gs_skel
        rules = givenlib.parse_given_parents(out)
        sig = self.signature(name)
        hits = []
        for idx, x in enumerate(rules):
            if x is None or x[0] == x[1]:
                continue
            if _GS_SKEL.sub('', x[0]) + '=' + _GS_SKEL.sub('', x[1]) not in skel:
                continue
            for g in want.get(givenlib.key(x[0], x[1], sig), ()):
                if g != name and g not in self.solved and axs(name) <= axs(g):
                    hits.append((g, idx))
        if not hits:
            return
        stamp = f'{int(time.time() * 1000)}_{tag}'
        d = os.path.join(a.given_scan, stamp, 'given'); os.makedirs(d, exist_ok=True)
        ax = set(givenlib.key(l, r, sig) for l, r in givenlib.axioms(name))
        with open(os.path.join(d, name), 'w') as f:
            for idx, x in enumerate(rules):
                if x is None or x[0] == x[1]:
                    continue
                k = givenlib.key(x[0], x[1], sig)
                f.write(f'{-1 if k in ax else 0}\t{idx}\t{k[0]}\t{k[1]}\t{x[2]}\t{x[3]}\n')
        with self._gs_lock, open(os.path.join(a.given_scan, 'hits.tsv'), 'a') as f:
            for g, idx in hits:
                f.write(f'{g}\t{os.path.basename(a.given_scan)}/{stamp}\t{name}\t{idx}\t0\t0\n')
        print(f'  given-scan: {name} derived {len(hits)} unsolved goal(s): {sorted(set(g for g, _ in hits))}', flush=True)

    def run_p9(self, name, hints):
        """(--variants p9, 18 Nov 20:40) Prover9 with the level's hints (the chain), 6 proven siblings either side as
        assumptions, 60 s: p9twee.py --live --chain as it ran beside production (exp16 on the 92 walls exp11's chain
        failed: 3 new, none of them among exp20's 160 s proofs; live, 4 in 350 runs on goals that had failed the 160 or
        320 s level). Inputs and proofs under LOOPDIR/p9var."""
        import p9twee, types
        P = getattr(self, '_p9', None)
        if P is None:
            ns = types.SimpleNamespace(loopdir=self.dir, outdir=os.path.join(self.dir, 'p9var'), lemmas=6, timeout=60.0,
                                       max_given=0, no_hints=False, prover9='/project/bin/prover9-new', chain=None,
                                       chain_sibs=10)
            P = self._p9 = p9twee.P9(ns); P._n = -1
        if P._n != len(self.solved):
            P.update(set(self.solved)); P._n = len(self.solved)
        n, ok, dt, rc, nh, nl, hl = P.run(name, hints or [])
        stats = f'P9 rc={rc} hints={nh} lemmas={nl}'
        res = None
        if ok:
            sig = self.signature(name)
            seen, res = set(), []
            for h in hl:
                l, r = h.split('\t', 1)
                k = canon_key(l, r, sig)
                if k[0] != k[1] and k not in seen:
                    seen.add(k); res.append(k)
            spath = os.path.join(self.dir, 'states', name + '.bin')
            if os.path.exists(spath):
                os.unlink(spath)   # (as for the other variants: the chain run's state is not needed)
        return name, ok, dt, stats, res

    def run_multi(self, names, hints, rnd):
        """--multi: one twee --multi-goal run for a window of unconditional goals of one
        original, with the union of their lemmas and the budget of all of them. Returns one
        result per goal; the window's hints go with its first proved goal."""
        a = self.a
        import lemmas
        lines = [l for l in open(os.path.join(PROB, names[0] + '.p'))
                 if l.startswith(('cnf(', 'fof(')) and 'conjecture' not in l]
        lem = {}
        if (a.lemmas or a.lemma_knn) and rnd > 0 and self.lemma_src:
            for n in names:
                if a.lemma_knn:
                    txt, _ = lemmas.lemma_problem_knn(n, self.lemma_src, a.lemmas, self.lemma_index, a.lemma_knn, a.lemma_after)
                else:
                    txt, _ = lemmas.lemma_problem(n, self.lemma_src, a.lemmas, a.lemma_after)
                for m in re.finditer(r'^fof\(lemma_\w+,axiom,(.*)\)\.\s*$', txt, re.M):
                    lem.setdefault(m.group(1).strip(), len(lem))
        lines += [f'fof(lemma_{i},axiom,{f}).\n' for f, i in lem.items()]
        lines += [f'cnf({n},negated_conjecture,{lemmas.negated_goal(n, lemmas.split(n)[1])}).\n' for n in names]
        path = os.path.join(self.dir, 'tmp', names[0] + '.multi.p')
        with open(path, 'w') as f:
            f.writelines(lines)
        T = self.timeout(rnd) * len(names)
        args = a.args.split()
        for i in range(len(args) - 1):
            if args[i] == '--max-cpu':
                args[i + 1] = str(float(args[i + 1]) * len(names))
        cmd = [a.twee, path, '--max-time', str(T), '--no-colour', '--quiet', '--no-proof',
               '--print-hints', '--multi-goal'] + args
        if self.model:
            m, v, gdir = self.model
            cmd += ['--rule-model', m, '--rule-vocab', v, '--rule-goal', self.goalfile(names[0])] + \
                   a.model_args.split()
        if hints:
            hpath = os.path.join(self.dir, 'tmp', names[0] + '.multi.hints')
            with open(hpath, 'w') as f:
                for h in hints:
                    f.write('\t'.join(h) + '\n')
            cmd += ['--hints-file', hpath]
        t0 = time.time()
        try:
            p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               timeout=T * (a.wall_factor if "--abstract-time" in a.args else 1) + 30)
            out = p.stdout.decode('utf8', 'replace')
        except subprocess.TimeoutExpired as e:
            out = (e.stdout or b'').decode('utf8', 'replace') + '\nKILLED\n'
        dt = time.time() - t0
        if a.keep_out:
            od = os.path.join(self.dir, 'r%d' % rnd, 'out'); os.makedirs(od, exist_ok=True)
            with open(os.path.join(od, names[0] + '.multi'), 'w') as f:
                f.write(f'WINDOW {" ".join(names)}\n' + out)
        if hints:
            os.unlink(hpath)
        os.unlink(path)
        got = {}
        stats = ''
        for line in out.splitlines():
            if line.startswith('SOLVEDGOAL '):
                w = line.split()
                got[w[1]] = w[2]
            elif line.startswith('HINTSTATS'):
                stats = line
        hs = []
        if got and 'HINTS-END' in out:
            L, G = hintlib.extract_hints(out)
            sig = self.signature(names[0])
            seen = set()
            for l, r in L + G:
                k = canon_key(l, r, sig)
                if l == r or k[0] == k[1] or k in seen:
                    continue
                seen.add(k); hs.append(k)
        res, first = [], True
        for n in names:
            if n in got:
                res.append((n, True, dt, f'MULTI {len(names)} {got[n]} {stats}', hs if first else []))
                first = False
            else:
                res.append((n, False, dt, f'MULTI {len(names)} {stats}', None))
        return res

    def after_hints(self, n):
        """--hint-after K: the statements of the next K unsolved unit goals of N's original, as
        hints (unproven, so never as axioms; hints do not affect soundness)."""
        import lemmas, unfold
        if not hasattr(self, '_goals_by_orig'):
            self._goals_by_orig = collections.defaultdict(list)
            for f in os.listdir(PROB):
                if '__goal_' in f and f.endswith('.p'):
                    o_, k_ = lemmas.split(f[:-2])
                    self._goals_by_orig[o_].append(k_)
            for v in self._goals_by_orig.values():
                v.sort()
        o, k = lemmas.split(n)
        out = []
        for j in self._goals_by_orig.get(o, []):
            if len(out) >= self.a.hint_after:
                break
            m = f'{o}__goal_{j}'
            if j <= k or m in self.solved:
                continue
            f = lemmas.conjecture(m)
            e = unfold.eq_of(f) if f and lemmas.unit_eq(f) else None
            if e:
                out.append((unfold.show(e[0]), unfold.show(e[1])))
        return out

    def start_vix(self):
        """(19 Nov, --variants kp / kd) the lemma indexes of those variants, built in a background thread from the
        current one: kp weights similarity by lemma use counts (--lemma-pop, default 0.3 here; the uses grep takes
        ~100 s on UL), kd adds MaSh-style proof dependencies (--lemma-deps, default 1; ~20 s on UL). Shallow copies:
        they share the base index's features and caches, with their own scoring and memo. Until the first build is
        in, the variants are not eligible (opts); later builds replace them, so a variant's index may lag by one."""
        a = self.a
        want = {v.partition('@')[0] for v in a.variants.split(',') if v} & {'kp', 'kd'}
        if a.lemma_ranker and (a.lemma_ranker_all or any(v.startswith('plr') or re.match(r'rk\d', v) for v in a.variants.split(','))):
            want.add('plr')
        if not want or self.vix_busy:
            return
        import copy, threading, lemmas
        base = self.lemma_index; names_ = sorted(self.solved); self.vix_busy = True
        def work():
            t_ = time.time(); new = {}
            try:
                if 'kp' in want:
                    ix = copy.copy(base); ix._memo = {}
                    ix.uses = lemmas.lemma_uses([self.dir]); ix.pop = a.lemma_pop or 0.3
                    new['kp'] = ix
                if 'kd' in want:
                    ix = copy.copy(base); ix._memo = {}
                    ix.deps, ix.dep_idf = lemmas.proof_deps(os.path.join(self.dir, 'hints'), names_)
                    ix.dep_w = a.lemma_deps or 1.0; ix.dep_n = a.lemma_dep_n
                    new['kd'] = ix
                if 'plr' in want:
                    # (23 Nov) the ranker's context: this loop's index, use counts (its kept outputs) and proof steps
                    sys.path.insert(0, os.path.join(HERE, 'exp'))
                    import lemmarank
                    ix = copy.copy(base); ix._memo = {}
                    deps = new['kd'].deps if 'kd' in new else lemmas.proof_deps(os.path.join(self.dir, 'hints'), names_)[0]
                    uses = new['kp'].uses if 'kp' in new else lemmas.lemma_uses([self.dir])
                    ctx = lemmarank.Ctx(parts=(ix, uses, deps, os.path.join(self.dir, 'hints')))
                    ctx.used_by()   # (the kept outputs' grep here, not at the first select in the main thread)
                    new['plr'] = lemmarank.Ranker(a.lemma_ranker, ctx=ctx)
                    if a.lemma_ranker_all:
                        new['plra'] = copy.copy(new['plr']); new['plra'].POOL = a.lemma_ranker_pool
                        new['plra'].MIX = a.lemma_ranker_mix
                self.vix = dict(self.vix, **new)
                print(f'  cascade: variant lemma indexes {sorted(new)} built in {time.time() - t_:.0f}s'
                      + (f' ({len(new["kp"].uses)} goals with uses)' if 'kp' in new else '')
                      + (f' ({len(new["kd"].deps)} proofs with deps)' if 'kd' in new else ''), flush=True)
            except Exception as e:
                print(f'  cascade: variant lemma indexes failed: {e!r}', flush=True)
            finally:
                self.vix_busy = False
        threading.Thread(target=work, daemon=True).start()

    def make_lemma_index(self):
        """The kNN lemma index over the proven goals; --lemma-pop: similarity weighted by lemma use counts, from
        --lemma-uses DIRS (then the loop's own goals are left out of the counts) or else from this loop's outputs."""
        import lemmas
        a = self.a
        uses = None
        if a.lemma_pop:
            if a.lemma_uses:
                uses = lemmas.lemma_uses(a.lemma_uses.split(','), exclude=set(self.names))
            else:
                uses = lemmas.lemma_uses([self.dir])
        deps = lemmas.proof_deps(os.path.join(self.dir, 'hints'), sorted(self.solved)) if a.lemma_deps else None
        return lemmas.LemmaIndex(sorted(self.solved), subsets=a.lemma_subsets, uses=uses, pop=a.lemma_pop,
                                 deps=deps, dep_w=a.lemma_deps, dep_n=a.lemma_dep_n)

    def deep_hints(self, n, lev, pools, two_sided=False):
        """A deeper level's hints: with --chain-level, from that level on the goal's chain (sibchain.py) once
        the records are in, else (or when the chain is empty) the usual hints."""
        a = self.a
        C = getattr(self, 'chains', None)
        if C is not None and lev >= a.chain_level and C.ready() and '__goal_' in n:
            import lemmas
            o, _ = lemmas.split(n)
            hs = C.chain(n, self.lemma_src.get(o, set()), a.chain_sibs, a.chain_max, two_sided=two_sided)
            if hs:
                return hs
        return self.hints_for(n, pools, None)

    def hints_for(self, n, pools, knn):
        a = self.a
        hs = self.hints_for1(n, pools, knn)
        if a.hint_after:
            seen = set((h[0], h[1]) for h in hs)
            hs = hs + [h for h in self.after_hints(n) if h not in seen]
        if a.hint_lemma_proofs:
            hs = hs + self.lemma_proof_hints(n, set((h[0], h[1]) for h in hs))
        return hs

    def lemma_proof_hints(self, n, seen, f=None):
        """(16 Nov, --hint-lemma-proofs F) the proof steps of N's kNN lemmas (proven goals of the same or weaker
        axioms, mostly of other originals) as hints with score factor F, after N's own pool"""
        import lemmas
        a = self.a
        if not a.lemma_knn or getattr(self, 'lemma_index', None) is None or not getattr(self, 'lemma_src', None):
            return []
        out = []
        for src in lemmas.knn_picks(n, self.lemma_src, a.lemmas, self.lemma_index, a.lemma_knn, a.lemma_after):
            try:
                lines = open(os.path.join(self.dir, 'hints', src)).read().splitlines()
            except OSError:
                continue
            for x in lines[:a.hint_lemma_proof_max]:
                w = x.split('\t')
                if len(w) >= 2 and (w[0], w[1]) not in seen:
                    seen.add((w[0], w[1])); out.append((w[0], w[1], str(f or a.hint_lemma_proofs)))
        return out

    def fill_lemmas(self, o):
        """(--variants sk) the fill lemmas of original O from the --climb-hints directories' true.tsv, as
        (label, TPTP formula); those that kept a goal's constants (x0, x1_2, constant: before 19 Nov 18:22) are left
        out, as they can match nothing; re-read with the climb hints"""
        self.climb_hints(o)
        return self.chcache[2].get(o, [])

    def climb_hints(self, o):
        """(--variants sk) the steps of climb.py's proofs for original O: DIR/fillhints/<target>/<tag> (real proofs of
        fill lemmas) first, then DIR/sketches/<target>/<tag> (proofs under assumptions or of weakened goals), oldest
        first, over the --climb-hints directories; re-scanned at most every 10 minutes (the live climber adds more)"""
        c_ = getattr(self, 'chcache', None)
        if c_ is None or time.time() - c_[0] > float(os.environ.get('LOOP_CLIMB_RESCAN', '600')):   # (smoke tests: shorter)
            by = collections.defaultdict(list); seen = collections.defaultdict(set); tmx = {}
            for d in (x for x in self.a.climb_hints.split(',') if x):
                for sub in ('fillhints', 'sketches'):
                    sd = os.path.join(d, sub)
                    if not os.path.isdir(sd):
                        continue
                    fs = []
                    for t in os.listdir(sd):
                        for g in os.listdir(os.path.join(sd, t)):
                            p = os.path.join(sd, t, g)
                            fs.append((os.path.getmtime(p), orig_of(t), p))
                            if sub == 'sketches':
                                tmx[t] = max(tmx.get(t, 0), fs[-1][0])
                    for _, o_, p in sorted(fs):
                        for l in open(p):
                            w = l.rstrip('\n').split('\t')
                            if not l.startswith('#') and len(w) >= 2 and (w[0], w[1]) not in seen[o_]:
                                seen[o_].add((w[0], w[1])); by[o_].append((w[0], w[1]))
            fl = collections.defaultdict(list); fseen = set()
            for d in (x for x in self.a.climb_hints.split(',') if x):
                p = os.path.join(d, 'true.tsv')
                if os.path.exists(p):
                    for l in open(p):
                        w = l.rstrip('\n').split('\t')
                        if len(w) >= 3 and (w[0], w[2]) not in fseen and not re.search(r'\b(x\d+(_\d+)?|constant)\b', w[2]):
                            fseen.add((w[0], w[2])); fl[w[0]].append((f'lemma_fill_{len(fl[w[0]])}', w[2]))
            self.chcache = c_ = (time.time(), by, fl)
            if getattr(self, 'climb_base', None) is not None:
                # (--retry-climb) goals whose newest sketch is newer than the last scan's (or than the cascade start)
                prev_ = getattr(self, 'climb_tm', {})
                new_ = {t for t, m in tmx.items() if m > max(prev_.get(t, 0), self.climb_base)}
                self.climb_new |= new_; self.climb_tm = tmx
                print(f'  --retry-climb: {len(new_)} goals newly climbed, {len(self.climb_new)} waiting', flush=True)
            print(f'  climb hints: {sum(len(v) for v in by.values())} steps of {len(by)} originals; fill lemmas: '
                  f'{sum(len(v) for v in fl.values())} of {len(fl)} originals', file=sys.stderr, flush=True)
        return c_[1].get(o, [])

    def pw_groups(self, n, hv):
        """(--variants pw) N's hints with their ProofWatch groups: the 4th column lists the solved siblings (numbered
        per original) whose proof steps contain the hint; the 3rd is the hint's factor, or '-' for the default.
        Cached per original until its solved count changes."""
        o = orig_of(n)
        sib = sorted(m for m in self.solved if orig_of(m) == o and m != n)
        c_ = getattr(self, 'pwcache', {}).get(o)
        if c_ is None or c_[0] != len(sib):
            g = collections.defaultdict(list)
            for i, m in enumerate(sib):
                for h in set((h[0], h[1]) for h in self.hints_of(m)):
                    g[h].append(i)
            self.pwcache = getattr(self, 'pwcache', {}); self.pwcache[o] = c_ = (len(sib), g)
        g = c_[1]
        out = []
        for h in hv:
            gs = g.get((h[0], h[1]))
            out.append((h[0], h[1], h[2] if len(h) > 2 else '-', ','.join(map(str, gs))) if gs else tuple(h))
        return out

    def hints_for1(self, n, pools, knn):
        a = self.a
        if a.pool.startswith('knn'):
            _, k, topn = a.pool.split(':')
            return [tuple(h.split('\t')) for h in knn.select(n, int(k), int(topn))]
        if a.pool.startswith('tier'):
            # kNN hints at the full boost, then the rest of the original's pool at a weaker factor F
            _, k, topn, f = a.pool.split(':')
            near = [tuple(h.split('\t')) for h in knn.select(n, int(k), int(topn))]
            seen = set(near)
            return near + [(l, r, f) for l, r in pools.get(self.pool_key(n), []) if (l, r) not in seen][:a.max_hints]
        hs = pools.get(self.pool_key(n), [])[:a.max_hints]
        if a.freq_factors:
            # weaker boosts for hints from few sibling proofs (their precision is far lower)
            steps = sorted((int(c), f) for c, f in (x.split(':') for x in a.freq_factors.split(',')))
            cnt = self.pool_cnt[self.pool_key(n)]
            def fac(h):
                c = cnt[h]
                for m, f in steps:
                    if c <= m:
                        return h + (f,)
                return h
            hs = [fac(h) for h in hs]
        return hs

    def cascade(self):
        """--cascade T0,T1,..: frontier deepening instead of rounds (pool original, online).

        A goal is retried at T0 whenever its sibling-lemma context (the nearest proven
        siblings, as lemmas.py picks them) has changed since its last attempt (a sibling
        nearer to it got proved) and it is at most --retry-gap places after a proven
        sibling. Otherwise the frontier is deepened: goals at most
        --frontier places after a proven sibling (in the set's goal order) run at the next
        budget level, resuming the saved state of their previous level (budget T[L] - T[L-1]).
        Deepening jobs leave --reserve workers free for the retries. --cascade-start L: the
        unsolved goals count as tried up to level L in their current context (e.g. 0 after a
        round at T0); -1: untried."""
        import bisect, lemmas
        a = self.a
        rnd = a.start
        T = [float(x) for x in a.cascade.split(',')]
        # --variants (18 Nov, portfolio): levels of the chain level's budget inserted after it, one per variant;
        # VAR[lev] is the variant of internal level lev (None for the cascade's own levels), LAB[lev] its results label
        # (the cascade's own levels keep their L<k>, so results of earlier runs map onto the same levels)
        VL = [v for v in a.variants.split(',') if v]
        CL_ = a.chain_level
        assert not VL or (0 <= a.chain_level < len(T) and not a.p9loop), '--variants needs --chain-level'
        VB = []   # (variant, the cascade level whose budget and hints it takes, the cascade level it follows)
        VA_ = a.variants_after if a.variants_after >= 0 else CL_
        for v in VL:
            nm, _, at = v.partition('@')
            assert (nm in ('two', 'unf', 'sub', 'sj', 'pool', 'r2', 'nom', 'nopg', 'x', 'p9', 'kp', 'kd', 'hl', 'pw', 'sk')
                    or nm in self.fv
                    or (nm and re.fullmatch(r'sk(k\d+)?(s\d+)?', nm))
                    or (nm and re.fullmatch(r'(k\d+)?(s\d+)?', nm))
                    or (nm and re.fullmatch(r'plr?(k\d+)?(s\d+)?', nm) and (not nm.startswith('plr') or a.lemma_ranker))
                    or (nm and re.fullmatch(r'rk\d+(s\d+)?', nm) and a.lemma_ranker)
                    or (nm and re.fullmatch(r'm\w+', nm) and a.model_fixed
                        and os.path.exists(os.path.join(os.path.dirname(a.model_fixed.split(',')[0]), 'r' + nm + '.bin')))), v
            # NAME@B: level B's budget and hints, after level B; NAME@B:F (19 Nov 16:30): level B's budget after level F
            # (pool@1:0: a fresh pool run at the chain level's budget, offered right after the 5 s level)
            b_, _, f_ = at.partition(':')
            VB.append((nm, int(b_), int(f_) if f_ else int(b_), at) if at else (nm, CL_, VA_, ''))
            assert 0 <= VB[-1][1] < len(T) and 0 <= VB[-1][2] < len(T), v
        # internal levels: each cascade level k, then the variants that follow it (in the order given); ORIG: the
        # cascade level of an internal level (for a variant: the level it follows, whose budget and hints it takes)
        # PREV: for a cascade level, the internal index of the cascade level before it (a resume's increment is
        # counted from that level's budget, not from a variant run in between)
        T0_ = T; T, VAR, LAB, ORIG, PREV = [], [], [], [], []; lastown = -1
        for k in range(len(T0_)):
            T.append(T0_[k]); VAR.append(None); LAB.append('L%d' % k); ORIG.append(k); PREV.append(lastown)
            lastown = len(T) - 1
            for nm, bl, af, at_ in VB:
                if af == k:
                    # (19 Nov 05:56, --variant-budget B) the variants after the chain level (no @) at budget B, not
                    # the chain level's: with a 40 s chain level (cascade 5,40,80,...) they stay at the 80 s their
                    # priors were measured at
                    vb_ = a.variant_budget if (a.variant_budget and bl == CL_ and ':' not in at_) else T0_[bl]
                    T.append(vb_); VAR.append(nm)
                    LAB.append('V' + nm + (f'@{at_}' if ':' in at_ else ('' if bl == CL_ else f'@{bl}')))
                    ORIG.append(bl); PREV.append(-1)
        if VL:
            print(f'  cascade: --variants: levels {list(zip(LAB, T))}', flush=True)
        IDX = {l: k for k, l in enumerate(LAB)}   # results label -> internal level
        # --ratio-order: each level's yield in proofs per CPU hour, from priors worth YW CPU hours (measured 18 Nov:
        # production's L1 and L2-like runs, the 80 s variants on the walls exp11's chain failed, exp21's 5 s variants
        # on goals whose fresh run failed) and this round's results since --chain-since-row
        # (18 Nov 18:50: the 80 s variants' priors are their yields conditional on the earlier members' failures, in the
        # order k60, two, unf, sub on the walls; alone they were 1.24, 0.76, 0.49, 0.42)
        # (18 Nov 20:14: conditional on the 80 s chain and its 160 s resume failing, exp20: k60 1.19, two 0.23, unf 0.47,
        # sub and nopg 0 of 68 each)
        # (20:40) Vp9: the live P9C worker, 4 proofs in 350 runs (~5.8 CPU h) on goals that had failed L2 or L3
        # (21:20) Vnom: exp22 N80, 1 new after the 160 s run, k60, p9, unf, two and nopg on the walls (0.23)
        YP = {'Vk60': 1.19, 'Vp9': 0.7, 'Vtwo': 0.23, 'Vunf': 0.47, 'Vsub': 0.05, 'Vnopg': 0.05, 'Vnom': 0.23, 'Vsj': 0.3,
              'Vpool': 0.5,
              'Vunf@0': 3.8, 'Vk60@0': 1.9}
        # the cascade's own levels by budget: the 80 s chain (production), its resume to 160 s (exp20, on the
        # increment), to 320 s (exp12 stage B)
        for k_, l_ in enumerate(LAB):
            if not VAR[k_] and k_ > 0:
                YP[l_] = {80.0: 1.16, 160.0: 1.77, 320.0: 0.21}.get(T[k_], 1.0)
        if a.far_deep:
            for k_, l_ in enumerate(LAB):
                if not VAR[k_] and 0 < k_ and k_ <= IDX.get('L%d' % a.far_deep, 0):
                    YP[l_ + 'f'] = a.far_deep_prior
        # (19 Nov 05:56, --priors L=Y,...) priors set by hand, e.g. for a new cascade's levels: a 40 s chain level from
        # the abstract times of ul56's 81 L1 proofs (50 within 40 s, at about half the CPU: 1.73 per CPU hour), and the
        # 40 -> 80 s resume after it (31 more: about 1.1)
        for x_ in a.priors.split(','):
            if x_:
                l_, _, y_ = x_.partition('=')
                YP[l_] = float(y_)
        print(f'  cascade: priors {dict((l_, YP[l_]) for l_ in LAB if l_ in YP)}', flush=True)
        # (--relabel OLD=NEW,... --relabel-until ROW) results rows before ROW of an earlier cascade take the labels of
        # the levels of the same budget in this one (cascade 5,80,160,320 -> 5,40,80,160,320: L1=L2,L2=L3,L3=L4), so a
        # goal's 80 s run counts as this cascade's 80 s level and its saved 80 s state resumes to 160 s
        RL = dict(x_.split('=') for x_ in a.relabel.split(',') if x_)
        assert all(v_ in IDX for v_ in RL.values()), RL
        # (19 Nov 10:42, --prior-weight) the prior's weight in CPU hours. In hints/exp/estcmp.py (predicting how each
        # window's proofs split among the members that ran in it, production's rows from 47,531) lighter is a little
        # better: 0.25 -1078, 0.5 -1081, 1 -1086, 2 -1093, 8 -1108
        YW = a.prior_weight
        ystat = collections.defaultdict(lambda: [0, 0.0])   # label -> [proofs, CPU s]
        # (20 Nov 19:36, --yield-discount N) the estimate from each label's proofs and CPU discounted by exp(-1/N) per
        # counted results row (all labels' rows, the clock of hints/exp/estcmp.py's 'disc'). From zero the rates fall by
        # two orders of magnitude, and a member measured early keeps its early rate: in Z6 after 4 hours Vunf@0 stood at
        # 23 proofs per CPU hour (2 in its last 291 runs) and L1 at 5.7 (9 of 16, all in the first hour), so L1 never ran
        # again. In estcmp's split test on Z6's rows the cumulative estimate scored -791, below flat (-616); discounted
        # over 1,000-3,000 rows -557/-580 (Z4: -622 against -395/-438). On production's rows the cumulative one stays
        # best (-2,040 against -2,338), as on 19 Nov (notes/2026-11-20-yield-discount.md)
        YD = math.exp(-1.0 / a.yield_discount) if a.yield_discount else 0.0
        ydis = collections.defaultdict(lambda: [0.0, 0.0, 0])   # label -> [proofs, CPU s, at row], discounted
        yrow = [0]
        def lyield0(l):
            if YD:
                k, c, r_ = ydis[l]; f_ = YD ** (yrow[0] - r_)
                return (k * f_ + YW * YP.get(l, 1.0)) / (c * f_ / 3600 + YW)
            k, c = ystat[l]
            return (k + YW * YP.get(l, 1.0)) / (c / 3600 + YW)
        # (19 Nov 09:35, --explore H) exploration in the ratio order: a label with less than H CPU hours of runs in this
        # round is estimated at no less than the best label that has H. With one global sort, a member whose estimate is
        # below the best live member never comes up, so it is never measured (ul60's lemma-set variants at prior 3 ran
        # 7-9 times in 45 minutes behind Vk60@0; exp27's 40 s chain level ran 4 times in an hour behind Vunf@0).
        EXL = set(a.explore_labels.split(',')) - {''} if a.explore_labels else None
        xbest = [0.0, -1]   # (the best measured label's estimate, the ystat version it was computed at)
        xver = [0]
        # (19 Nov 16:40, --reexplore W:R; user: "go ahead with the periodic re-exploration") a label that had its
        # --explore hours but got less than R CPU hours among the last W CPU hours of all counted runs is explored
        # again (estimated at no less than the best measured label) until it has R in the window. A label that fell
        # below the live members is otherwise never re-measured as the goals change: from 06:00 to 16:24 on 19 Nov,
        # L2-L4 and the 80 s variants never ran. The window is in CPU, in row order, so a restart's replay rebuilds
        # it exactly.
        RXW, RXR = ((float(x_) * 3600 for x_ in a.reexplore.split(':')) if a.reexplore else (0.0, 0.0))
        gcpu = [0.0]                                   # CPU s of all counted rows so far
        ywin = collections.defaultdict(collections.deque)   # label -> (gcpu after the row, CPU s) in the window
        ywsum = collections.defaultdict(float)         # label -> CPU s in the window
        def ynote(l, k, c):
            ystat[l][0] += k; ystat[l][1] += c; xver[0] += 1
            if YD:
                yrow[0] += 1; v_ = ydis[l]; f_ = YD ** (yrow[0] - v_[2])
                v_[0] = v_[0] * f_ + k; v_[1] = v_[1] * f_ + c; v_[2] = yrow[0]
            gcpu[0] += c
            if RXW:
                ywin[l].append((gcpu[0], c)); ywsum[l] += c
        def recent(l):
            q = ywin[l]; cut = gcpu[0] - RXW
            while q and q[0][0] <= cut:
                ywsum[l] -= q.popleft()[1]
            return ywsum[l]
        def lyield(l):
            if not a.explore or (EXL is not None and l not in EXL):
                return lyield0(l)
            if ystat[l][1] >= a.explore * 3600 and not (RXW and l != 'L0' and recent(l) < RXR):
                return lyield0(l)
            if xbest[1] != xver[0]:
                xbest[:] = [max([lyield0(m) for m in list(ystat) if m != 'L0' and ystat[m][1] >= a.explore * 3600]
                                or [0.0]), xver[0]]
            return max(lyield0(l), xbest[0])
        pools = self.build_pools(); cnt = self.pool_cnt
        if a.model:
            self.train_model(rnd)
        self.lemma_src = {o: set(v) for o, v in lemmas.by_original(self.solved).items()}
        if a.lemma_knn:
            self.lemma_index = self.make_lemma_index()
            self.start_vix()
        if a.chain_level >= 0:
            # (18 Nov, exp3/exp8) runs at level >= --chain-level take the chain of the goal's nearest proven
            # siblings below as hints (sibchain.py), not the original's pool; records load in the background
            import sibchain
            self.chains = sibchain.Chains(self.dir, records=a.chain_records or None)
            print(f'  cascade: --chain-level {a.chain_level}: chain hints of the {a.chain_sibs} nearest proven siblings'
                  f' (records {a.chain_records or "of this loop"})', flush=True)
        # --retry-knn (15 Nov): fresh 20 s runs in the full current context proved 6 of 35 goals the
        # cascade held as stalled (~30 proofs/CPU-h); all six used kNN lemmas from other originals
        # proven since their last run, a change the sibling context and pool growth do not see
        knn_at, knn_cur, kgen = {}, {}, [0, time.time(), len(self.solved)]
        kfile = os.path.join(self.dir, 'knn_at.tsv')
        RK = a.retry_knn and a.lemma_knn
        if RK and os.path.exists(kfile):
            for l in open(kfile):
                w = l.rstrip('\n').split('\t')
                if len(w) == 2 and l.endswith('\n'):
                    knn_at[w[0]] = frozenset(filter(None, w[1].split(',')))
        def knn_sig(n):
            v = knn_cur.get(n)
            if v is None or v[0] != kgen[0]:
                v = knn_cur[n] = (kgen[0], frozenset(lemmas.knn_picks(n, self.lemma_src, a.lemmas, self.lemma_index,
                                                                      a.lemma_knn, a.lemma_after)))
            return v[1]
        def knnch(n):
            return RK and (n not in knn_at or knn_sig(n) != knn_at[n])
        kf = open(kfile, 'a') if RK else None
        kft = [0.0]   # (21 Nov) knn_at.tsv is flushed at most every 5 s: a flush per dispatch took ~0.8 ms of the main thread
        # (21 Nov 00:52) --knn-ctx: with --fail-order a goal was retried fresh only when its sibling context changed or
        # its hint pool grew; a new kNN lemma did not count (only --sched-model looked at knnch). In Z6, of the proofs
        # after the first hour whose last lemma to be proved was a kNN lemma, 56% came over 10 minutes after it, and
        # nearly all at the first run after it (notes/2026-11-21-roots.md). Here, after each kNN rebuild, a goal
        # one of whose new proofs would enter the top --knn-ctx K of its kNN lemmas (score above its K-th recorded
        # pick) counts as having a new context: it joins the retry list (it stays open to the deeper levels too).
        # (01:20) K, not all --lemma-knn: in the smoke test a top-30 entry flagged most failed goals at every
        # rebuild; in Z6 ranks 0-9 were 57% of the late kNN-last proofs.
        KC = bool(a.knn_ctx and RK and a.fail_order and not a.sched_model)
        kth, knew, kprev = {}, set(), [frozenset(self.solved)]
        # (--knn-drift M, 22 Nov) per goal: the similarity of its --lemma-knn-th kNN lemma at its last fresh run (kmin),
        # and how many proofs found since then score above it (kdc), i.e. roughly how many of its kNN lemmas are new.
        # In exp54's control (LAA), Z7's unsolved goals in Z7's final context, the goals proved at the first run had a
        # median of 6 new kNN lemmas since Z7's last run on them, the failed ones 2; with 5 or more new, 73 of 181
        # proved (40%), with fewer 51 of 613 (8%) (hints/exp/knndrift.py LAA Z7 at 09:32). Z7 had last run the proved
        # ones at a median of 173 of its 480 minutes.
        KD = bool(KC and a.knn_drift)
        kmin, kdc, kdv = {}, collections.Counter(), {}
        kcf = open(os.path.join(self.dir, 'knn_ctx.tsv'), 'a') if KC else None
        if RK:
            print(f'  cascade: --retry-knn: {len(knn_at)} goals with a recorded kNN lemma set', flush=True)
        byo = collections.defaultdict(list)   # the set's goals and the proven goals of their originals
        for n in set(self.names) | set(self.solved):
            if '__goal_' in n:
                byo[orig_of(n)].append(n)
        origs = {orig_of(n) for n in self.names}
        byo = {o: L for o, L in byo.items() if o in origs}
        for o in byo:
            byo[o].sort(key=lambda n: lemmas.split(n)[1])
        srt = {}   # original -> sorted proven goal numbers (dropped when a proof arrives)
        # ctx() runs for every waiting goal several times in every pass (Z0, 51,784 goals from zero: 43M
        # calls, most of the dispatcher's time, 6 of 12 workers idle), so it is cached per original and
        # dropped with srt
        ctxc = {}   # original -> {(name, after): ctx}
        gnum = {n: lemmas.split(n) for n in self.names if "__goal_" in n}   # name -> (original, goal number)
        def heads():
            hs = set()
            for L in byo.values():
                for i in range(len(L) - 1, -1, -1):
                    if L[i] in self.solved:
                        if i + 1 < len(L):
                            hs.add(L[i + 1])
                        break
                else:
                    hs.add(L[0])
            return hs
        def ctx(n, after=None):
            o, k = gnum[n] if n in gnum else lemmas.split(n)
            c_ = ctxc.get(o)
            if c_ is None:
                c_ = ctxc[o] = {}
            v_ = c_.get((n, after))
            if v_ is None:
                v_ = c_[(n, after)] = ctx_(o, k, after)
            return v_
        def ctx_(o, k, after):
            if o not in srt:
                srt[o] = sorted(self.lemma_src.get(o, ()))
            pr = srt[o]
            i = bisect.bisect_left(pr, k)
            below = pr[max(0, i - a.lemmas):i]
            if not (a.lemma_after if after is None else after):
                return tuple(below)
            # as lemmas.lemma_problem: the a.lemmas nearest proven siblings on either side
            near = sorted(below + pr[i:i + a.lemmas], key=lambda j: (abs(k - j), j))[:a.lemmas]
            return tuple(sorted(near))
        # --line-gaps R,F: distances in lines of the original Prover9 proof (AIM60k's LADR files
        # name each goal's proof line). The goals were picked in stripes 3..55 lines apart, so a
        # gap of one goal can be 3 lines or 55; success falls with the line distance (UL r5:
        # L0 retries 32% within 13 lines, 12% beyond 21).
        gl = {}
        if a.line_gaps:
            R, F = (int(x) for x in a.line_gaps.split(','))
            for l in open(a.goal_lines):
                n, x = l.split()
                gl[n] = int(x)
        def gaps():
            """unsolved goal -> (places after the nearest proven goal below it (in the set),
            proof lines after it (with --line-gaps; else the places again))."""
            g = {}
            for o, L in byo.items():
                last = None
                for i, n in enumerate(L):
                    if n in self.solved:
                        last = i
                    elif last is None:
                        g[n] = (10**6, 10**6)
                    else:
                        g[n] = (i - last, gl[n] - gl[L[last]] if gl else i - last)
            return g
        def may_retry(n, g):
            return g[n][0] <= a.retry_gap or (gl and g[n][1] <= R)
        def may_deepen(n, g):
            return g[n][0] <= a.frontier or (gl and g[n][1] <= F)
        # --cascade-start -1: nothing tried yet, so the goals near a proof all get a T0 run first
        # --cascade-was-below: the earlier attempts had lemmas from below only, so with
        # --lemma-after exactly the goals that now get lemmas from above are retried
        att = {n: ((ctx(n, False if a.cascade_was_below else None), a.cascade_start) if a.cascade_start >= 0
                   else (None, -1))
               for n in self.names if n not in self.solved}
        # (21 Nov 04:50, --quick Q) with --fail-order (not the learned scheduler) a goal's first fresh run in the round has
        # a budget of Q seconds; if it fails the goal is not counted as failed (nf) and waits, untried, behind the goals
        # never run (qf), for its first run at T0. In P2J (half2 from zero, 5 h) the first runs took 13.1 CPU hours, 10.3 of
        # them on the 6,211 that failed; of the 17,309 first-run proofs 14,904 came within 1 s (86%), 16,341 within 2 s.
        # The frontier's first pass would then take about a third of the time.
        QK = bool(a.quick and a.fail_order and not a.sched_model)
        rtf = set()   # (--retry-time) the futures of failed-before goals' fresh runs at its shorter limit
        htf = set()   # (--head-time) the futures of class h's chain-level runs at its shorter limit
        sbud = {}     # goal -> the budget its saved deep state has reached (a resume runs the rest of its level's)
        qd, qf, qfut = set(), set(), set()   # goals that had their quick run; of those, failed and waiting; its futures
        # (18 Nov 22:38) tiers; (23:48) optional attempts. A variant level is an attempt a goal may take at any time after
        # the cascade level it follows, once per context. Only the cascade's own levels are ordered: a resume needs the
        # state of the level before it. With --ratio-order a goal's next attempt is its option of highest current yield, so
        # a variant that has stopped paying no longer holds back the goal's next level. (With tiers, 22:38-23:48, a goal had
        # to try every variant after a level before the next level; before them, 22:38, the order was fixed, and every goal
        # ran the unfolded 5 s level, 0.39 per CPU hour in ul54, before the 60-lemma one, 5.5.) Without --ratio-order: the
        # order given, the lowest internal level first. att[n][1]: the highest cascade level N ran in its current context;
        # VTRIED[n]: the variant levels N ran in that context (both start over with each fresh run).
        FOL = []   # internal level -> the internal index of the cascade level it follows (its own for a cascade level)
        for k_ in range(len(T)):
            FOL.append(k_ if not VAR[k_] else FOL[k_ - 1])
        NOWN = []   # internal level -> the internal index of the next cascade level after it (len(T): none)
        for k_ in range(len(T)):
            j_ = k_ + 1
            while j_ < len(T) and VAR[j_]:
                j_ += 1
            NOWN.append(j_)
        VLEVS = [k_ for k_ in range(len(T)) if VAR[k_]]
        vtried = collections.defaultdict(set)
        import zlib
        def chs(c):
            """a context's short hash, for the results rows (c=)"""
            return '%08x' % (zlib.crc32(repr(c).encode()) & 0xffffffff)
        def opts(n):
            """N's possible next internal levels: its next cascade level, and the untried variants after the cascade
            levels it ran"""
            h = att[n][1]
            if h < 0:
                return [0]
            o_ = [v for v in VLEVS if FOL[v] <= h and v not in vtried[n]
                  and (VAR[v] not in ('kp', 'kd') or VAR[v] in self.vix)   # (kp, kd: once their index is in)
                  and (not (str(VAR[v]).startswith('plr') or re.match(r'rk\d', str(VAR[v]))) or 'plr' in self.vix)]   # (plr: once the ranker is in)
            if NOWN[h] < len(T):
                o_.append(NOWN[h])
            return o_
        # (19 Nov, exp24) --far-deep K: goals far from the frontier may also take the cascade's own levels 1..K. Such a
        # run is counted apart, under its level's label with an f (L1f), as its yield differs from the near goals'; its
        # results row keeps the level's label (for replay) and adds a column f=1.
        FD = IDX.get('L%d' % a.far_deep, 0) if a.far_deep else 0
        def flab(x, far):
            return LAB[x] + 'f' if far and 0 < x <= FD and not VAR[x] else LAB[x]
        def nxt(n, ok=None, far=False):
            """N's next internal level of those OK allows (len(T): none left)."""
            o_ = [x for x in opts(n) if ok is None or ok(x)]
            if not o_:
                return len(T)
            return max(o_, key=lambda x: (lyield(flab(x, far)), -x)) if a.ratio_order else min(o_)
        running = {}   # future -> (name, level)
        frun = set()   # (--far-deep) the futures of far goals' deep runs
        nf = collections.Counter()   # goal -> its failed fresh (T0) runs in this round (--fail-order)
        nfb = {}   # --fail-reset: goal -> its places after the nearest proven goal below at its last failure
        # --orig-rate: (original, fresh run?) -> its runs' proofs and runs, each older run weighing 0.9 per
        # newer one of the same original and kind (about its last 10), and the last 500 of each kind overall
        ors = collections.defaultdict(float); orc = collections.defaultdict(float)
        org = {True: collections.deque(maxlen=500), False: collections.deque(maxlen=500)}
        origs = sorted({v[0] for v in gnum.values()})
        ob0, obd = {}, {}
        def orate(o):
            """the original's estimated proof rates: a fresh run, a deeper level (the latter's prior is the
            former scaled by the overall ratio)"""
            G0 = org[True]; p0 = (sum(G0) + 1) / (len(G0) + 10)
            GD = org[False]; pd = (sum(GD) + 1) / (len(GD) + 10)
            v0 = (ors[(o, True)] + 5 * p0) / (orc[(o, True)] + 5)
            return v0, (ors[(o, False)] + 5 * v0 * pd / p0) / (orc[(o, False)] + 5)
        rdir = os.path.join(self.dir, 'r%d' % rnd); os.makedirs(rdir, exist_ok=True)
        if a.cascade_continue and os.path.exists(os.path.join(rdir, 'results.tsv')):
            # a restarted round: the levels this round already tried (in the current context)
            k0 = 0; fresh = set(); kc = 0; kold = 0
            nrl = 0
            for ri, line in enumerate(open(os.path.join(rdir, 'results.tsv'))):
                f = line.rstrip('\n').split('\t')
                rl_ = False
                if RL and ri < a.relabel_until and len(f) >= 5 and f[4] in RL:
                    f[4] = RL[f[4]]; nrl += 1; rl_ = True
                # (--relabel-nostat L,...: relabelled rows of these new labels are of another member, e.g. a fresh
                # 80 s run as the 40 -> 80 s resume, and do not count in its yield)
                if (len(f) >= 5 and f[4] in IDX and ri >= a.chain_since_row
                        and not (rl_ and f[4] in a.relabel_nostat.split(','))):
                    l_ = f[4] + 'f' if 'f=1' in f[7:] else f[4]
                    ynote(l_, f[1] == 'THM', float(f[2]))
                if 'q=1' in f[7:]:
                    # (--quick) a quick first run: proved, or failed and waiting for its first T0 run
                    qd.add(f[0])
                    if f[1] == 'NO' and f[0] in att:
                        qf.add(f[0])
                    continue
                if len(f) >= 5 and f[0] in att and f[4] in IDX:
                    lev = ORIG[IDX[f[4]]]   # (the cascade's own level number)
                    if a.chain_since_row and ri < a.chain_since_row and lev >= max(1, a.chain_level):
                        # (--chain-since-row R: a deep run before row R had the pool's hints; the goal gets
                        # its chain-level run again, fresh with the chain; 1,032 unsolved goals at 11:55)
                        lev = IDX['L%d' % max(0, a.chain_level - 1)]; kc += 1
                    else:
                        lev = IDX[f[4]]
                    if lev == 0 and f[1] == 'NO':
                        nf[f[0]] += 1
                    # (18 Nov 23:48) rows from 23:48 on name their run's context (c=): a row of another context is not an
                    # attempt in the current one. A fresh run (L0) starts its context's attempts over, so a goal reopened by
                    # a new proof keeps its deeper levels to go after a restart. (Replay kept the round's highest level: at
                    # 23:45, 892 unsolved goals had deeper runs only before their latest fresh run.)
                    cf = f[6][2:] if len(f) >= 7 and f[6].startswith('c=') else None
                    n_ = f[0]
                    if cf is not None and cf != chs(ctx(n_)):
                        kold += 1
                        continue
                    if lev == 0:
                        fresh.add(n_); att[n_] = (ctx(n_), 0); vtried.pop(n_, None); k0 += 1
                    elif VAR[lev]:
                        vtried[n_].add(lev); k0 += 1
                        if FOL[lev] > att[n_][1]:
                            att[n_] = (ctx(n_), FOL[lev])
                    elif lev > att[n_][1]:
                        att[n_] = (ctx(n_), lev); k0 += 1
            if RL:
                print(f'  cascade: --relabel: {nrl} rows before row {a.relabel_until} relabelled {RL}', flush=True)
            print(f'  cascade: continuing round {rnd}, {k0} level updates from its results, {kold} rows of older contexts'
                  + (f' ({kc} deep rows before row {a.chain_since_row} capped below --chain-level)' if a.chain_since_row else ''),
                  flush=True)
            if a.fresh_first:
                # a goal with no fresh run in this round only resumed states of earlier rounds and
                # contexts (--cascade-start 0): a fresh T0 run first (on 97 goals that failed L1 this
                # way, fresh 20 s proved 28/63 of those without one, 8/34 of the others)
                # (a count of its own: nf is the --fail-order counter; UL40 died on it, 17 Nov 16:24)
                nff = 0
                for n in att:
                    if n not in fresh:
                        att[n] = (None, -1); nff += 1
                print(f'  cascade: --fresh-first: {nff} goals without a fresh run in round {rnd}', flush=True)
        # --retry-hints G: also retry (fresh, at T0) a goal whose original's hint pool has grown by
        # the factor G since its last fresh run. Resuming does not use new hints well (the saved
        # queue was scored without them): on 32 gap-1 goals that failed L1, resuming to 320 s
        # proved 0/13, a fresh 80 s run 8/32, mostly goals whose pool had grown by 25% or more.
        hp = {}   # goal -> size of its pool at its last fresh run
        def psz(n):
            return len(pools.get(self.pool_key(n), ()))
        if a.retry_hints:
            # history: hints= of each goal's last fresh run, relative to the latest run of its pool
            lastL0, latest = {}, {}
            for r in range(1, rnd + 1):
                p = os.path.join(self.dir, 'r%d' % r, 'results.tsv')
                if not os.path.exists(p):
                    continue
                for line in open(p):
                    f = line.rstrip('\n').split('\t')
                    m = re.search(r'hints=(\d+)', f[3]) if len(f) >= 4 else None
                    if not m:
                        continue
                    h = int(m.group(1))
                    # (19 Nov 04:06) both from fresh (L0) rows only: a deep or variant row's hints= counts its chain,
                    # 60 lemmas' or unfolded hints, not the pool, and as the latest row of its original it made the
                    # pool look grown (every goal of the smoke test's restart ran again, from its fresh run)
                    if (f[4] if len(f) >= 5 and f[4][:1] in ('L', 'V') else 'L0') == 'L0':   # (V<name>: --variants)
                        lastL0[f[0]] = h; latest[self.pool_key(f[0])] = h
            for n in att:
                k = self.pool_key(n)
                hp[n] = psz(n) * lastL0[n] / latest[k] if n in lastL0 and latest.get(k) else psz(n)
            print(f'  cascade: hint pools grown by {a.retry_hints}x since the last fresh run: '
                  f'{sum(1 for n in att if psz(n) >= hp[n] * a.retry_hints)} goals', flush=True)
        # (24 Nov, exp78) --retry-climb: a goal climbed since the cascade started or since its last fresh run counts as
        # grown, so the next pass gives it a fresh run, and the sk members its new climb hints. Without it, 127 of
        # CLS71's first 149 climbed targets had no production run after their climb (notes/2026-11-24-cond-replay.md)
        if a.retry_climb:
            self.climb_base = time.time() - 3600 * a.retry_climb_hours; self.climb_new = set()
            crf = open(os.path.join(self.dir, 'climbretry.tsv'), 'a')   # (time, goal): each retry a climb caused
        def grown(n):
            return (a.retry_hints and psz(n) >= hp[n] * a.retry_hints) or (a.retry_climb and n in self.climb_new)
        # --sched-model M: order the fresh runs by a model's predicted success (schedmodel.py on
        # schedfeats.py features). Above all it weighs whether the nearest proven goal below
        # changed since the goal's last failed fresh run (UL r5: 43% then, 11-15% otherwise,
        # at any distance); on the last 40% of r5 its top quarter proved 43% vs 29% by distance.
        SM = H = None; sc = {}; over = collections.Counter(); startctx = {}; calib = [0.0, 0, 0]
        auto0 = collections.deque(maxlen=a.sched_pmin_auto or 1)   # (ok, wall s, predicted p) of fresh runs
        auto1 = collections.deque(maxlen=a.sched_pmin_auto or 1)   # (ok, wall s, 0) of resumes
        if a.sched_model:
            import schedfeats, schedmodel
            SM = schedmodel.load_model(a.sched_model)
            gl_ = gl or {l.split()[0]: int(l.split()[1]) for l in open(a.goal_lines)}
            H = schedfeats.History(self.names, gl_, c6='nfail_c6' in SM['feats'])
            t_ = time.time(); H.replay(self.dir); H.R.set_solved(self.solved)
            lmin = math.log(a.sched_pmin / (1 - a.sched_pmin))
            print(f'  cascade: --sched-model: history replayed in {time.time()-t_:.0f}s', flush=True)
        def score(n):
            o = orig_of(n); v = sc.get(n)
            if v is None or v[0] != over[o]:
                x_ = H.feats(n)[0]
                v = sc[n] = (over[o], schedmodel.score(SM, x_), x_['lgap'])
            return v[1]
        t0 = time.time(); new = 0; done_n = 0
        def add_proof(n, rnd, dt, hs):
            if H:
                H.add(n); over[orig_of(n)] += 1
            att.pop(n, None)
            self.solved[n] = (rnd, dt)
            key = self.pool_key(n)
            cnt[key].update(hs)
            self.count_uncond(n, hs)
            pools[key] = [h for h, _ in cnt[key].most_common()]
            o, k = lemmas.split(n)
            self.lemma_src[o] = self.lemma_src.get(o, set()) | {k}
            srt.pop(o, None); ctxc.pop(o, None)
        # --sync: proofs that other processes (climb.py --live, merge.py) append to solved.tsv
        # after writing their hints file join the pools and lemmas as if found here
        sync_f = open(os.path.join(self.dir, 'solved.tsv'), 'rb')
        sync_f.seek(self.solved_off); sync_t = 0; nsync = 0
        def sync():
            nonlocal nsync
            while True:
                pos = sync_f.tell()
                line = sync_f.readline().decode('utf8', 'replace')
                if not line.endswith('\n'):   # (none, or a row still being written: read it next time)
                    sync_f.seek(pos)
                    break
                w = line.rstrip('\n').split('\t')
                if len(w) < 2 or w[0] in self.solved:
                    continue
                hp_ = os.path.join(self.dir, 'hints', w[0])
                if not os.path.exists(hp_):
                    continue
                hs = [tuple(x.rstrip('\n').split('\t')[:2]) for x in open(hp_) if '\t' in x]
                add_proof(w[0], rnd, float(w[2]) if len(w) > 2 else 0.0, hs)
                nsync += 1
        with open(os.path.join(rdir, 'results.tsv'), 'a') as rf, \
             open(os.path.join(self.dir, 'solved.tsv'), 'a') as sf, \
             ThreadPoolExecutor(a.j) as ex:
            tm = [0.0, 0.0, 0.0, 0.0]   # the main thread's seconds: scheduling passes, submitting, waiting, results
            t_r = None
            retry, deep, far, light, last_full = [], [], [], False, -1e18
            rq = []   # (--retry-class: the failed-before goals of the retry list, a mix class of their own)
            hq = []   # (--head-class: heads whose next own level is L1, a mix class of their own)
            pdur = 0.0   # the last full pass's seconds (without a kNN index rebuild)
            # --mix M: runs of three kinds, near retries (r), goals beyond the retry gaps (f: far, and goals
            # never run) and deeper levels (d); each kind with waiting goals keeps M of the workers, the
            # other slots go to the kind with the most proofs per run second over its last 300 runs; the
            # seconds its running jobs have taken so far count as spent without a proof (a 320 s resume takes
            # ~25 wall minutes: until one ended, the prior kept the deeper levels first, ul39 17 Nov)
            ycls = {c: collections.deque(maxlen=300) for c in 'rfdqh'}; rcls = {}; ncls = collections.Counter()
            rt0 = {}   # future -> its start
            def yld(c):
                now = time.time()
                return (sum(x[0] for x in ycls[c]) + 0.5) / (sum(x[1] for x in ycls[c]) + 5.0
                                                             + sum(now - rt0[f] for f in rt0 if rcls.get(f) == c))
            while True:
                if t_r is not None:
                    tm[3] += time.time() - t_r
                if a.sync and time.time() - sync_t >= a.sync:
                    sync(); sync_t = time.time()
                    if a.retry_climb:
                        self.climb_hints('')   # (a rescan at most every 10 minutes marks newly climbed goals)
                busy = {n for n, _ in running.values()}
                tq_ = time.time()
                if tq_ - t0 < a.cascade_hours * 3600:
                    # --pass-every S: the full pass (every waiting goal: gaps, contexts, pools; on 51,784 goals
                    # from zero 134 of the main thread's 180 s) at most every S seconds; between them the
                    # lists it made are used up, each goal checked again when it is taken
                    # (and at most every 8 times the last full pass's length: --fail-order's list of every
                    # waiting goal took 0.2-0.35 s a pass, Z3 kept 5-7 of its 12 workers busy, REPORT 2at)
                    light = bool(a.pass_every and (retry or deep or far or rq or hq)
                                 and tq_ - last_full < max(a.pass_every, 8 * pdur))
                    if not light:
                        last_full = tq_; krb = 0.0
                        g = gaps()
                        if a.orig_rate:
                            # (in bins of 0.1, all above 0.9 in one: from zero, when nearly every run proves,
                            # the order stays nearest first; the learned scheduler's per-original ranking
                            # starved originals there, 2aq)
                            for o in origs:
                                v0, vd = orate(o); ob0[o] = -min(9, int(10 * v0)); obd[o] = -min(9, int(10 * vd))
                        if RK and (time.time() - kgen[1] >= a.knn_refresh or len(self.solved) - kgen[2] >= 300):
                            t_ = time.time()
                            oinfo_ = self.lemma_index.info if KC else None
                            self.lemma_index = self.make_lemma_index()
                            self.start_vix()
                            kgen[:] = [kgen[0] + 1, time.time(), len(self.solved)]; krb = time.time() - t_
                            print(f'  cascade: --retry-knn: kNN index rebuilt ({len(self.solved)} proofs, '
                                  f'{time.time()-t_:.0f}s)', flush=True)
                            if KC:
                                t_ = time.time(); ix_ = self.lemma_index
                                new_ = [m for m in self.solved if m not in kprev[0] and m in ix_.info]
                                kprev[0] = frozenset(self.solved); nh_ = 0; hn_ = []
                                for n in [n for n in kth if n in self.solved or n not in att]:
                                    del kth[n]; knew.discard(n); kmin.pop(n, None); kdc.pop(n, None)
                                nd_ = 0
                                for n, th in kth.items():
                                    if n in knew and not KD:
                                        continue
                                    if n not in ix_.info:
                                        if n not in oinfo_:
                                            continue
                                        ix_.info[n] = oinfo_[n]
                                    if KD:
                                        # (--knn-drift: every new proof is scored, also for goals already waiting, so
                                        # that the retry class can go by the count)
                                        km_ = kmin.get(n, 0.0); hit_ = False; c_ = 0
                                        for m in new_:
                                            s_ = ix_.sim(n, m)
                                            if s_ > km_:
                                                c_ += 1
                                                if s_ > th:
                                                    hit_ = True
                                        if c_:
                                            kdc[n] += c_
                                        # (--knn-drift-after MIN, 22 Nov) the count admits goals only after MIN minutes;
                                        # it is kept from the start. exp55: the drift retries cost 216 at 30 minutes
                                        # and 149 at 60, and gave +109 at 120 and +122 at 180 (P2Z against P2X)
                                        kd_on_ = not a.knn_drift_after or time.time() - t0 >= a.knn_drift_after * 60
                                        if n not in knew and (hit_ or (kd_on_ and kdc[n] >= a.knn_drift)):
                                            knew.add(n); nh_ += 1; hn_.append(n); nd_ += 0 if hit_ else 1
                                    elif any(ix_.sim(n, m) > th for m in new_):
                                        knew.add(n); nh_ += 1; hn_.append(n)
                                krb += time.time() - t_
                                print(f'  cascade: --knn-ctx: {nh_} goals gain a kNN lemma from the {len(new_)} new '
                                      f'proofs ({len(knew)} waiting, {time.time()-t_:.1f}s): {" ".join(hn_[:4])}'
                                      + (f' (--knn-drift: {nd_} by the count only)' if KD else ''),
                                      flush=True)
                        if SM and RK:
                            # best predicted first; the kNN check (~27 ms a goal) only as far as needed
                            free = a.j - len(running)
                            retry = []; cand = {}; kbudget = [150]   # (uncached kNN checks per pass: ~4 s)
                            def kcheck(n):
                                v_ = knn_cur.get(n)
                                if v_ is None or v_[0] != kgen[0]:
                                    if kbudget[0] <= 0:
                                        return False
                                    kbudget[0] -= 1
                                return knnch(n)
                            for v, n in sorted((-score(n), n) for n in att if n not in busy):
                                if ctx(n) != att[n][0] or grown(n) or n not in knn_at:
                                    cand[n] = -v
                                elif -v >= lmin and sc[n][2] <= a.sched_max_lgap and len(retry) < free and kcheck(n):
                                    cand[n] = -v
                                else:
                                    continue
                                if -v >= lmin and sc[n][2] <= a.sched_max_lgap and len(retry) < free:
                                    retry.append((v, n))
                        elif SM:
                            cand = {n: score(n) for n in att
                                    if n not in busy and (ctx(n) != att[n][0] or grown(n))}
                            retry = sorted((-v, n) for n, v in cand.items()
                                           if v >= lmin and sc[n][2] <= a.sched_max_lgap)
                        elif a.fail_order:
                            # --fail-order: every goal with a new context (with --far-retry also those beyond
                            # the retry gaps) in one list, fewest failed fresh runs first, then near before
                            # far, then nearest. In Z1's second hour a goal's first run proved 51% (365 proofs
                            # per run hour), one that had failed before 4-6% (17-29 an hour), on 61% of the
                            # workers' time; Z2 after 30 min 88% (1,749 an hour) against 7-17% (52-106)
                            nfg = nf.get; fr = a.fail_reset; nbg = nfb.get; obg = ob0.get
                            if a.quick_near:
                                # (--quick-near, 21 Nov 10:50) near before quick-failed: a near goal's T0 run after a
                                # failed quick run comes before a far goal's quick run (exp49's P2Q quick-ran the whole far
                                # tail first, 30-60 min: 162 of 6,337 proved, while 8,966 near quick-failed goals waited)
                                retry = sorted((nfg(n, 0) if not fr or nbg(n) == g[n][0] else 0, 0 if may_retry(n, g) else 1,
                                                1 if n in qf else 0, obg(gnum[n][0], 0), g[n][1], gnum[n][1], n) for n in att
                                               if n not in busy and (ctx(n) != att[n][0] or grown(n) or n in knew)
                                               and (a.far_retry or may_retry(n, g)))
                            else:
                                retry = sorted((nfg(n, 0) if not fr or nbg(n) == g[n][0] else 0, 1 if n in qf else 0,
                                                obg(gnum[n][0], 0), 0 if may_retry(n, g) else 1, g[n][1], gnum[n][1], n) for n in att
                                               if n not in busy and (ctx(n) != att[n][0] or grown(n) or n in knew)
                                               and (a.far_retry or may_retry(n, g)))
                        else:
                            retry = sorted((g[n][1], gnum[n][1], n) for n in att
                                           if n not in busy and (ctx(n) != att[n][0] or grown(n)) and may_retry(n, g))
                        # (20 Nov 18:36) --retry-class: with --fail-order the list has every goal never failed in the
                        # round before any goal that failed once and has a new context since. In Z6 the first runs of
                        # all 51,784 goals ended at about 150 minutes; then 1,096 of 2,331 such retries proved in
                        # half an hour (47%), while the last first runs proved 3% (notes/2026-11-20-z6.md). Here the
                        # failed-before goals are their own --mix class 'q', with a share and a yield of their own
                        if a.retry_class and a.mix and a.fail_order and not SM:
                            rq = [x for x in retry if x[0] > 0]; retry = [x for x in retry if x[0] == 0]
                            # (--knn-drift-order-after MIN, 22 Nov 20:39) --fail-order's usual order (fewest failures
                            # first) until MIN minutes. In P2Z the count alone admitted 13 goals by minute 30 and 54 by
                            # 60 (179 in 6 h), so the sort is the likelier cause of its early cost (-216 at 30 minutes)
                            if KD and (not a.knn_drift_order_after or time.time() - t0 >= a.knn_drift_order_after * 60):
                                # (--knn-drift) the most new kNN lemmas first (capped at 10), then the usual order
                                rq.sort(key=lambda x: (-min(kdc.get(x[-1], 0), 10),) + x)
                        else:
                            rq = []
                        uset = set()
                        if SM and a.sweep_first:
                            # --sweep-first: goals never run in this round go first, in goal order across the
                            # originals. The scheduler's model was trained on retries; from zero it ranked one
                            # original's goals first and starved the others (LZ4, 16 Nov: 427 runs, all of
                            # a_of_aa, 232 proofs at 10 min against 806 without the scheduler)
                            un = [n for _, _, n in sorted((gnum[n][1], gnum[n][0], n) for n in att
                                                          if n not in busy and att[n] == (None, -1))]
                            if un:
                                uset = set(un)
                                retry = [(0, n) for n in un] + [x for x in retry if x[-1] not in uset]
                        deep_running = collections.Counter(orig_of(n) for n, l in running.values() if l > 0)
                        # --head-first: an original's tail head (the goal after its last proven goal)
                        # deepens first, and only heads go to levels >= --head-only-from. A head's
                        # proof starts a chain (the goal above gets a new context, ~50%); at 06:45 the 95
                        # heads held 4,851 of the 8,335 unsolved goals behind them, and 93 had never run
                        # beyond 80 s (median 416 wall s in all)
                        # (hds, not hs: a run's result reuses hs for its hints, None when it failed; ORE and ORF
                        # died on `n in hs` after 70 min, 17 Nov 14:15)
                        hds = heads() if a.head_first else set()
                        # (heads first for the levels below --head-only-from, at any level: a head's
                        # 320 s resume, ~30% x a chain of ~2, pays about as well per CPU-second as an
                        # 80 s resume of another goal, ~20%; at 06:58 2,185 goals waited for one)
                        hof = IDX.get('L%d' % a.head_only_from, len(T)) if a.head_only_from else len(T)
                        # (--variants NAME@0 levels are open to every goal whose fresh run failed, not only those
                        # near the frontier: exp21, 4 of 300 such goals proved unfolded at 5 s, 3.8 per CPU hour)
                        # (--ratio-order: by the estimated yield of the goal's next level, highest first; the level
                        # itself is the second-to-last entry)
                        deep = sorted((int(not (n in hds and j_ < hof)),
                                       -lyield(flab(j_, not md_)) if a.ratio_order else j_,
                                       obd.get(gnum[n][0], 0), deep_running[gnum[n][0]], g[n][1], gnum[n][1],
                                       not md_, j_, n)
                                      for n in att
                                      if n not in busy and ctx(n) == att[n][0] and not grown(n)
                                      # (the levels open to N: a goal far from the frontier only gets the variants of
                                      # the fresh level; chosen among those, as a variant no longer comes first)
                                      for md_ in (may_deepen(n, g) or n in hds,)
                                      for j_ in (nxt(n, lambda x, n=n, md_=md_: (md_ or ORIG[x] == 0
                                                                                  or (not VAR[x] and x <= FD))
                                                     and (n in hds or not a.head_only_from or x < hof), not md_),)
                                      if j_ < len(T))
                        # (21 Nov 01:40) --head-class: Z6 ended with 1,120 heads (the goal right after a proven
                        # sibling) unsolved, 875 of them proved by production; it ran L1 16 times in 8 hours, 3 on those
                        # heads. With --ratio-order a head's next level is the open level with the best label estimate
                        # (a 5 s variant, until all are tried) and the deep list goes by that estimate, so L1 entries
                        # came last behind thousands of variant runs. Here the heads whose next own cascade level is L1
                        # (in their current context) are a mix class of their own (h), dispatched at L1, nearest first
                        # (notes/2026-11-21-head-class.md)
                        if a.head_class and a.mix and 'L1' in IDX:
                            l1_ = IDX['L1']
                            hq = sorted((g[n][1], gnum[n][1], False, l1_, n) for n in att
                                        if n not in busy and n in g and g[n][0] == 1 and ctx(n) == att[n][0]
                                        and not grown(n) and l1_ in opts(n))
                            if hq:
                                hs_ = {x[-1] for x in hq}
                                deep = [x for x in deep if not (x[-2] == l1_ and x[-1] in hs_)]
                        far = []
                        if SM and a.far_retry and (a.mix or len(running) + len(retry) + len(deep) < a.j):
                            far = sorted((-v, n) for n, v in cand.items()
                                         if (v < lmin or sc[n][2] > a.sched_max_lgap) and n not in uset)[:a.j]
                        elif a.far_retry and not (a.fail_order and not SM) and (a.mix or len(running) + len(retry) + len(deep) < a.j):
                            # --far-retry: idle slots retry (fresh) the goals beyond the retry gaps too,
                            # nearest first, after everything else
                            far = heapq.nsmallest(a.j, ((g[n][1], gnum[n][1], n) for n in att
                                                        if n not in busy and (ctx(n) != att[n][0] or grown(n))
                                                        and not may_retry(n, g)))
                    if not light:
                        pdur = max(0.0, time.time() - tq_ - krb)
                    tm[0] += time.time() - tq_; tq_ = time.time()
                    while len(running) < a.j and (retry or deep or far or rq or hq):
                        if a.mix:
                            cn_ = collections.Counter(rcls.values())
                            av = [c for c, L in (('r', retry), ('f', far), ('d', deep), ('q', rq), ('h', hq)) if L
                                  and (c not in 'dh' or cn_['d'] + cn_['h'] < a.j - a.reserve)]
                            if not av:
                                break
                            low = [c for c in av if cn_[c] < a.mix * a.j]
                            if a.floor_ratio and low and (not a.floor_ratio_until
                                                          or time.time() - t0 < a.floor_ratio_until * 60):
                                # (--floor-ratio-until MIN, 22 Nov) only in the first MIN minutes: Z8 led Z7 by
                                # 1,820 at 1 hour and trailed by 471 at 4 (notes/2026-11-22-z8.md)
                                # (--floor-ratio K, 21 Nov 13:25) a class of --floor-classes keeps its floor only
                                # while K times its yield reaches the best class's: in Z7's first 30 minutes the q
                                # and h floors held half a worker of six at 77 and 12 proofs per run-hour against the
                                # first runs' 6,885 (8-9% fewer runs than Z7C); later the first runs' yield falls
                                # and the floors come back
                                ym_ = max(yld(c) for c in av)
                                low = [c for c in low if c not in a.floor_classes or a.floor_ratio * yld(c) >= ym_]
                            cl = min(low, key=lambda c: cn_[c]) if low else max(av, key=yld)
                        else:
                            cl = ('r' if retry else 'f') if retry or (far and not deep) else 'd'
                        if cl not in 'dh':
                            n = (retry if cl == 'r' else rq if cl == 'q' else far).pop(0)[-1]; lev = 0
                            # (never a goal already running: a full pass's lists predate this pass's own
                            # submissions, so a goal taken as deep first came round again as a retry; both runs
                            # share tmp/<goal>.hints, and ul44 died on the second unlink, 18 Nov 09:29)
                            if any(m == n for m, _ in running.values()):
                                continue
                            if light and (n not in att or n in busy or not (ctx(n) != att[n][0] or grown(n) or n in knew)):
                                continue
                            if KC and n in knew and ctx(n) == att[n][0] and not grown(n):
                                kcf.write(f'{time.time() - t0:.0f}\t{n}\n'); kcf.flush()
                            qk_ = QK and n not in qd and not nf.get(n)
                            if qk_:
                                qd.add(n)
                            t0_ = a.retry_time if a.retry_time and not qk_ and nf.get(n) else T[0]
                            qf.discard(n)
                            att[n] = (ctx(n), 0); vtried.pop(n, None)
                            if a.retry_climb and n in self.climb_new:
                                self.climb_new.discard(n)
                                crf.write(f'{time.time():.0f}\t{n}\n'); crf.flush()
                            if RK:
                                knn_at[n] = knn_sig(n)
                                kf.write(f'{n}\t{",".join(sorted(knn_at[n]))}\n')
                                if tq_ - kft[0] > 5:
                                    kf.flush(); kft[0] = tq_
                            if KC:
                                knew.discard(n)
                                sc_ = sorted((self.lemma_index.sim(n, m) for m in knn_at[n]), reverse=True)
                                kth[n] = sc_[a.knn_ctx - 1] if len(sc_) >= a.knn_ctx else 0.0
                                if KD:
                                    kdv[n] = kdc.pop(n, 0)
                                    kmin[n] = sc_[a.lemma_knn - 1] if len(sc_) >= a.lemma_knn else 0.0
                            if a.retry_hints:
                                hp[n] = psz(n)
                            # fresh in the new context; its state replaces any older one, so deepening
                            # continues this search
                            # (--p9loop: no states; the goal's matcher lemmas carry over instead)
                            # (--lean-states: a goal that may not deepen now keeps no state; a 10 MB state
                            # took 20-30% of a failing 5 s run's wall time, and 97% of Z4's 13,427 were never
                            # resumed; were it to deepen later, its next level starts over with the full budget)
                            # (--no-fresh-states: no fresh run keeps one; in the second hour of ORE, 2,000 runs,
                            # failing fresh runs took 68% of the workers' time and only 1% of runs resumed)
                            keep = (not a.no_fresh_states and
                                    (not a.lean_states or len(T) < 2 or may_deepen(n, g) or n in hds))
                            if qk_:
                                fut = ex.submit(self.run_one, n, self.hints_for(n, pools, None), rnd,
                                                a.quick, 'nosave', a.cascade_cpu * a.quick)
                                qfut.add(fut)
                            else:
                                fut = ex.submit(self.run_one, n, self.hints_for(n, pools, None), rnd,
                                                t0_, False if a.p9loop else ('fresh' if keep else 'nosave'),
                                                a.cascade_cpu * t0_)
                                if t0_ != T[0]:
                                    rtf.add(fut)
                        else:
                            if sum(1 for _, l in running.values() if l > 0) >= a.j - a.reserve:
                                break
                            x_ = (hq if cl == 'h' else deep).pop(0); lev, n = x_[-2], x_[-1]; fd_ = x_[-3]
                            if any(m == n for m, _ in running.values()):
                                continue
                            if light and (n not in att or lev not in opts(n) or ctx(n) != att[n][0] or grown(n)):
                                continue
                            # (19 Nov 03:56) a level that takes chain hints waits for the chain records, which load in a
                            # background thread: before they are in, deep_hints falls back to the original's pool. exp24's
                            # first 80 s runs, dispatched at the start, got the pool that way, and so would a production
                            # restart's first deep runs.
                            # It waits (up to 2 minutes, then the pool as before); skipping it instead ended exp24's loop at
                            # once, with nothing else to run.
                            C_ = getattr(self, 'chains', None)
                            if (C_ is not None and not C_.ready() and '__goal_' in n
                                    and (ORIG[lev] >= a.chain_level or VAR[lev] in ('two', 'x'))):
                                t_ = time.time()
                                while not C_.ready() and time.time() - t_ < 120:
                                    time.sleep(0.1)
                                print(f'  cascade: waited {time.time() - t_:.1f} s for the chain records'
                                      f' ({"in" if C_.ready() else "not in; the pool instead"})', flush=True)
                            if VAR[lev]:
                                vtried[n].add(lev); att[n] = (ctx(n), max(att[n][1], FOL[lev]))
                            else:
                                att[n] = (ctx(n), lev)
                            sp = os.path.join(self.dir, 'states', n + '.bin')
                            # --p9loop (P9loop deepening): a fresh run of the level's increment, with the
                            # matcher lemmas of the goal's earlier runs and its next ordering, not a resume
                            # (--chain-level L: level L runs fresh with the chain, the setting exp3/exp8 tested;
                            # resuming the 5 s pool state kept the queue's pool scores, --no-resume-requeue, so
                            # the chain reached only new pairs; ul43/ul44 ran that way, 08:28-12:00)
                            ol = ORIG[lev]   # (the cascade level; for a variant, the one it follows)
                            fc = (getattr(self, 'chains', None) is not None and ol == a.chain_level and not VAR[lev]
                                  and not a.p9loop)
                            v_ = VAR[lev]
                            if v_:
                                # (--variants) fresh, at the budget of the level it follows, with that level's hints
                                # (the pool below the chain level; x and two: the chain at any level), no state: the
                                # state of the level it follows stays for the next level
                                if v_ == 'pool':
                                    hv = self.hints_for(n, pools, None)
                                elif v_ in ('two', 'x'):
                                    hv = self.deep_hints(n, max(ol, a.chain_level), pools, two_sided=(v_ == 'two'))
                                else:
                                    hv = self.deep_hints(n, ol, pools) if ol > 0 else self.hints_for(n, pools, None)
                                if v_ == 'hl':
                                    # (19 Nov 10:15) the proof steps of the goal's kNN lemmas as extra hints at factor
                                    # --hl-factor (16 Nov, 2ap: F = 0.1 and 0.01 each +1 -2 against the pool, union 7-8
                                    # of 150 against 6; dropped then as not better on count)
                                    hv = list(hv) + self.lemma_proof_hints(n, set((h[0], h[1]) for h in hv), a.hl_factor)
                                elif re.fullmatch(r'sk(k\d+)?(s\d+)?', v_ or ''):
                                    # (19 Nov 18:00; user: "why not collect the climb hints anyway?") the pool plus the
                                    # steps of the original's climb proofs (sketch proofs with assumptions, weakened goals,
                                    # fill lemmas) from --climb-hints directories, after the pool, at the default boost
                                    seen_ = set((h[0], h[1]) for h in hv)
                                    hv = list(hv) + [h for h in self.climb_hints(orig_of(n)) if h not in seen_]
                                elif v_ == 'pw':
                                    # (19 Nov, ProofWatch, Goertzel et al. ITP 2018, as in ENIGMAWatch section 2.3) each
                                    # pool hint carries the solved siblings whose proofs contain it; twee
                                    # --eqhint-watch moves a hint's boost from --pw-factor toward its own as its
                                    # best source proof completes
                                    hv = self.pw_groups(n, hv)
                                fut = ex.submit(self.run_one, n, hv, rnd, T[lev], False, a.cascade_cpu * T[lev], 0, v_)
                            else:
                                # (--head-time S, 21 Nov) a head's chain-level run in class h at S; the state it saves
                                # has reached S, so the next level's resume runs to that level's full budget
                                ht_ = bool(fc and cl == 'h' and a.head_time and a.head_time < T[lev])
                                if ht_:
                                    b = a.head_time
                                elif fc:
                                    b = T[lev]
                                elif a.p9loop:
                                    b = T[lev] - T[PREV[lev]]
                                elif os.path.exists(sp):
                                    # (without --head-time exactly as before: the increment over the previous level)
                                    b = T[lev] - (min(sbud.get(n, T[PREV[lev]]), T[lev] - 1) if a.head_time
                                                  else T[PREV[lev]])
                                else:
                                    b = T[lev]
                                fut = ex.submit(self.run_one, n, self.deep_hints(n, ol, pools), rnd,
                                                b, 'fresh' if fc else not a.p9loop, a.cascade_cpu * b)
                                sbud[n] = b if ht_ else T[lev]
                                if ht_:
                                    htf.add(fut)
                                if fd_ and lev <= FD:
                                    frun.add(fut)   # (--far-deep: a far goal's run, counted under the f label)
                        running[fut] = (n, lev); rcls[fut] = cl; ncls[cl] += 1; rt0[fut] = time.time()
                        if H and lev == 0:   # (its features, context and predicted success, for observe())
                            x_, c_ = H.feats(n)
                            startctx[n] = (c_, 1 / (1 + math.exp(-score(n))), x_)
                    tm[1] += time.time() - tq_
                    if light and len(running) < a.j and not (retry or deep or far or rq or hq):
                        last_full = -1e18; t_r = None   # (the kept lists ran dry: a full pass now)
                        continue
                if not running:
                    if a.sync and time.time() - t0 < a.cascade_hours * 3600:
                        # nothing to run: wait for proofs from the side workers (new contexts)
                        time.sleep(a.sync); sync(); sync_t = time.time()
                        if a.retry_climb:
                            self.climb_hints('')
                        continue
                    break
                tq_ = time.time()
                fin, _ = wait(list(running), return_when=FIRST_COMPLETED)
                tm[2] += time.time() - tq_; t_r = time.time()
                for f in fin:
                    n0, lev = running.pop(f)
                    fl_ = f in frun; frun.discard(f)
                    n, ok, dt, stats, hs = f.result()
                    ycls[rcls.pop(f, 'r')].append((1 if ok else 0, dt)); rt0.pop(f, None)
                    qk_ = f in qfut; qfut.discard(f)
                    rt_ = f in rtf; rtf.discard(f)
                    ht1 = f in htf; htf.discard(f)
                    if a.orig_rate:
                        k_ = (orig_of(n), lev == 0)
                        ors[k_] = ors[k_] * 0.9 + (1 if ok else 0); orc[k_] = orc[k_] * 0.9 + 1
                        org[lev == 0].append(1 if ok else 0)
                    if lev == 0 and not ok and qk_:
                        if n in att:
                            att[n] = (None, -1); qf.add(n)   # (--quick: its first T0 run still to come)
                    elif lev == 0 and not ok:
                        if a.fail_reset:
                            # (counted since the nearest proven goal below last changed)
                            gb = g[n][0] if n in g else None
                            nf[n] = nf[n] + 1 if nfb.get(n) == gb else 1; nfb[n] = gb
                        else:
                            nf[n] += 1
                    done_n += 1
                    if H:
                        c_, p_, x_ = startctx.pop(n, (None, 0.0, None)) if lev == 0 else (None, 0.0, None)
                        H.observe(n, ok, LAB[lev], c_, x_); over[orig_of(n)] += 1
                        if lev == 0:
                            calib[0] += p_; calib[1] += 1; calib[2] += ok
                            if a.sched_retrain and calib[1] % a.sched_retrain == 0:
                                # the runs the model picks drift from those it learned on
                                # (ABb: 81+ lines with a new context 21%, predicted 25%)
                                SM = schedmodel.train_rows(H.rows, SM['feats'], recent=a.sched_recent)
                                sc.clear()
                                print(f'  cascade: --sched-retrain: model retrained on {len(H.rows)} rows', flush=True)
                    if H and a.sched_pmin_auto:
                        (auto0 if lev == 0 else auto1).append((ok, dt, p_ if lev == 0 else 0.0))
                    rf.write(f'{n}\t{"THM" if ok else "NO"}\t{dt:.2f}\t{stats}\t{LAB[lev]}\tt={time.time()-t0:.0f}'
                             f'\tc={chs(att[n][0]) if n in att else "-"}' + ('\tf=1' if fl_ else '')
                             + ('\tab=1' if T[lev] > T[0] and VAR[lev] != 'p9' and self.ab_arm(n) else '')
                             + ('\tq=1' if qk_ else '') + ('\tr=1' if rt_ else '') + ('\tht=1' if ht1 else '')
                             + (f'\tkd={kdv.pop(n)}' if KD and lev == 0 and n in kdv else '') + '\n'); rf.flush()
                    l_ = LAB[lev] + 'f' if fl_ else LAB[lev]
                    ynote(l_, 1 if ok else 0, dt)
                    if ok and n in self.solved:
                        pass   # (synced from another process meanwhile: keep its row and hints)
                    elif ok:
                        new += 1
                        with open(os.path.join(self.dir, 'hints', n), 'w') as hf:
                            for l, r in hs:
                                hf.write(f'{l}\t{r}\n')
                        sf.write(f'{n}\t{rnd}\t{dt:.2f}\n'); sf.flush()
                        add_proof(n, rnd, dt, hs)
                    for lgx, lgo in getattr(self, 'listened', {}).pop(n, []):
                        # (--listen) a listened goal this run proved, rerun as a real goal with its proof printed
                        # (listen_credit): recorded like a proof of this loop; the kept output is trust.py's record
                        lgu = next((ln.split()[1:] for ln in lgo.splitlines() if ln.startswith('USEDAXIOMS')), None)
                        if lgx in self.solved or os.path.exists(os.path.join(self.dir, 'hints', lgx)) or lgu is None or \
                                any(u.startswith('assume_') or re.match(r'lemma_knn_\d+$', u) for u in lgu):
                            print(f'  listen: {lgx} (in a run of {n}) not recorded: '
                                  + ('solved meanwhile' if lgx in self.solved else
                                     'its hints file exists (solved elsewhere, not yet synced)'
                                     if os.path.exists(os.path.join(self.dir, 'hints', lgx)) else 'no usable record'),
                                  flush=True)
                            continue
                        lgh = self.output_hints(lgx, lgo)
                        if not lgh:
                            continue
                        new += 1
                        if a.keep_out:
                            # (25 Nov 23:30) in DIR/listen/rN/out, not DIR/rN/out: a run of LGX itself, started before
                            # this credit, would overwrite its kept output there (nil3_29__goal_475's did, a GaveUp).
                            # trust.py scans DIR/*/rN/out as dir DIR/listen, whose hints link to DIR/hints
                            lgd = os.path.join(self.dir, 'listen', 'r%d' % rnd, 'out'); os.makedirs(lgd, exist_ok=True)
                            if not os.path.lexists(os.path.join(self.dir, 'listen', 'hints')):
                                os.symlink('../hints', os.path.join(self.dir, 'listen', 'hints'))
                            with open(os.path.join(lgd, lgx), 'w') as lgf:
                                lgf.write(lgo)
                        if a.keep_proofs:
                            try:
                                self.proof_write(lgx, lgo)
                            except Exception as e_:
                                print(f'  listen: {lgx} proof_write error {e_!r}', flush=True)
                        with open(os.path.join(self.dir, 'hints', lgx), 'w') as hf:
                            for l, r in lgh:
                                hf.write(f'{l}\t{r}\n')
                        sf.write(f'{lgx}\t{rnd}\t0.00\n'); sf.flush()
                        rf.write(f'{lgx}\tTHM\t0.00\tLISTEN in {n}\tlisten\tt={time.time()-t0:.0f}\n'); rf.flush()
                        add_proof(lgx, rnd, 0.0, lgh)
                        print(f'  listen: {lgx} proved in a run of {n}, recorded', flush=True)
                    if done_n % 50 == 0 and H and a.sched_pmin_auto and len(auto0) >= 100 and len(auto1) >= 50:
                        # --sched-pmin-auto: a fresh run pays as well as a resume when its actual success
                        # p0 = (resume proofs per wall second) x (mean fresh wall seconds); the scheduler's
                        # p is calibrated by (fresh proofs / fresh predicted) over the window
                        r1 = sum(x[0] for x in auto1) / max(1e-9, sum(x[1] for x in auto1))
                        c0 = sum(x[1] for x in auto0) / len(auto0)
                        k = sum(x[0] for x in auto0) / max(1e-9, sum(x[2] for x in auto0))
                        pm = min(0.3, max(0.003, r1 * c0 / max(k, 0.05)))
                        lmin = math.log(pm / (1 - pm))
                        print(f'  cascade: --sched-pmin-auto: {pm:.4f} (resumes {r1*3600:.2f} proofs/h, '
                              f'fresh {c0:.1f} s, calibration {k:.2f})', flush=True)
                    if done_n % 50 == 0:
                        print(f'  cascade: {done_n} runs, new={new}, {len(running)} running, '
                              f'{time.time()-t0:.0f}s' + (f', synced={nsync}' if a.sync else '')
                              + f', main s: pass {tm[0]:.0f} submit {tm[1]:.0f} wait {tm[2]:.0f} results {tm[3]:.0f}'
                              + (', mix ' + ' '.join(f'{c} {ncls[c]} {3600*yld(c):.0f}/h' for c in 'rfd' + 'q' * bool(a.retry_class) + 'h' * bool(a.head_class)) if a.mix else '')
                              + (f', fresh {calib[2]}/{calib[1]} (predicted {calib[0]:.0f})' if H else '')
                              + ((', est ' + ' '.join(f'{l_} {lyield(l_):.1f}' for l_ in sorted(ystat, key=lambda m: -lyield(m))[:6]))
                                 if a.ratio_order and done_n % 500 == 0 else ''),
                              file=sys.stderr, flush=True)
        msg = f'cascade: {done_n} runs new {new} total {len(self.solved)}/{len(self.names)} {time.time()-t0:.0f}s'
        print(msg, file=sys.stderr, flush=True)
        with open(os.path.join(self.dir, 'log.txt'), 'a') as lf:
            lf.write(msg + '\n')
        return new

    def round(self, rnd):
        a = self.a
        todo = [n for n in self.names if n not in self.solved or (a.rerun_solved and rnd > 0)]
        if a.online:
            # earlier goals of each original first: their proofs feed the later ones in the same round
            todo.sort(key=lambda n: (int(n.rsplit('__goal_', 1)[1]) if '__goal_' in n else 0, n))
        pools = {}
        knn = None
        hinted = rnd > 0 or (a.hints_extra and a.hints_from_start)
        if hinted:
            if a.pool.startswith(('knn', 'tier')):
                import hintsel
                knn = hintsel.KNN(os.path.join(self.dir, 'hints'), list(self.solved))
                for d in (a.hints_extra.split(',') if a.hints_extra else []):
                    for f in os.listdir(d):
                        if f not in knn.hints:
                            L = [l.rstrip('\n') for l in open(os.path.join(d, f)) if '\t' in l]
                            if L:
                                knn.add(f, L)
            if not a.pool.startswith('knn'):
                pools = self.build_pools()
                cnt = self.pool_cnt   # updated online
        if a.model and (rnd > 0 or a.given_extra or a.model_fixed):
            self.train_model(rnd)
        if a.lemmas or a.lemma_knn:
            import lemmas
            self.lemma_src = lemmas.by_original(self.solved)  # proven before this round
            if a.lemma_knn:
                self.lemma_index = self.make_lemma_index()
        rdir = os.path.join(self.dir, 'r%d' % rnd)
        os.makedirs(rdir, exist_ok=True)
        t0 = time.time(); new = 0
        with open(os.path.join(rdir, 'results.tsv'), 'w') as rf, \
             open(os.path.join(self.dir, 'solved.tsv'), 'a') as sf, \
             ThreadPoolExecutor(a.j) as ex:
            knn_new = []   # online: proofs not yet in the kNN index (it is rebuilt in batches)
            knn_t = [time.time()]
            streak = collections.Counter()   # --give-up: consecutive failures per original (in completion order)
            units = [[n] for n in todo]
            if a.multi > 1:
                # windows of up to MULTI consecutive unconditional goals of one original (goal order)
                import lemmas
                units, cur = [], {}
                for n in todo:
                    if '__goal_' not in n or lemmas.negated_goal(n, 0) is None:
                        units.append([n]); continue
                    o = orig_of(n)
                    if o not in cur or len(cur[o]) >= a.multi:
                        cur[o] = []; units.append(cur[o])
                    cur[o].append(n)
            def jobs():
                for u in units:
                    n = u[0]
                    if a.give_up and streak[orig_of(n)] >= a.give_up:
                        continue
                    if a.online and knn is not None and knn_new and (len(knn_new) >= 50 or time.time() - knn_t[0] > 120):
                        for m, L in knn_new:
                            knn.add(m, L)
                        knn_new.clear(); knn_t[0] = time.time()
                    hints = self.hints_for(n, pools, knn) if hinted else []
                    if rnd > 0 and not hints and not a.rerun_unhinted:
                        continue
                    yield u, hints
            def results():
                # at most 4*j runs queued, so results are written as they come
                pending = set(); it = jobs()
                while True:
                    while len(pending) < (a.j if a.online else 4 * a.j):
                        nxt = next(it, None)
                        if nxt is None:
                            break
                        u = nxt[0]
                        if len(u) > 1:
                            pending.add(ex.submit(self.run_multi, u, nxt[1], rnd))
                        else:
                            for v in range(max(1, a.p9_parallel)):   # Bigloop: P runs of the goal at once
                                pending.add(ex.submit(lambda n=u[0], h=nxt[1], v=v: [self.run_one(n, h, rnd, variant=v)]))
                    if not pending:
                        return
                    done, pending = wait(pending, return_when=FIRST_COMPLETED)
                    for f in done:
                        yield from f.result()
            futs = []
            for k, r in enumerate(results()):
                futs.append(None)
                n, ok, dt, stats, hs = r
                rf.write(f'{n}\t{"THM" if ok else "NO"}\t{dt:.2f}\t{stats}\tt={time.time()-t0:.0f}\n'); rf.flush()
                streak[orig_of(n)] = 0 if ok else streak[orig_of(n)] + 1
                if ok and n in self.solved:
                    # --rerun-solved: solved again; keep the shorter proof's hints
                    hp = os.path.join(self.dir, 'hints', n)
                    if not os.path.exists(hp) or len(hs) < sum(1 for _ in open(hp)):
                        with open(hp, 'w') as hf:
                            for l, r in hs:
                                hf.write(f'{l}\t{r}\n')
                elif ok:
                    new += 1
                    self.solved[n] = (rnd, dt)
                    sf.write(f'{n}\t{rnd}\t{dt:.2f}\n'); sf.flush()
                    with open(os.path.join(self.dir, 'hints', n), 'w') as hf:
                        for l, r in hs:
                            hf.write(f'{l}\t{r}\n')
                    if a.online and hinted:
                        # the new proof joins the pools for the runs not yet started
                        if knn is not None and hs:
                            knn_new.append((n, [f'{l}\t{r}' for l, r in hs]))
                        if not a.pool.startswith('knn'):
                            key = self.pool_key(n)
                            cnt[key].update(hs)
                            self.count_uncond(n, hs)
                            pools[key] = [h for h, _ in cnt[key].most_common()]
                        if getattr(self, 'lemma_src', None) is not None and '__goal_' in n:
                            o, gk = lemmas.split(n)
                            self.lemma_src[o] = self.lemma_src.get(o, set()) | {gk}  # copy: workers read it
                if (k + 1) % 200 == 0:
                    print(f'  round {rnd}: {k+1}/{len(todo)} new={new} {time.time()-t0:.0f}s',
                          file=sys.stderr, flush=True)
        msg = (f'round {rnd}: ran {len(futs)} new {new} total {len(self.solved)}/{len(self.names)} '
               f'{time.time()-t0:.0f}s')
        print(msg, file=sys.stderr, flush=True)
        with open(os.path.join(self.dir, 'log.txt'), 'a') as lf:
            lf.write(msg + '\n')
        return new

def make_parser():
    ap = argparse.ArgumentParser()
    ap.add_argument('set')
    ap.add_argument('dir')
    ap.add_argument('--rounds', type=int, default=4)
    ap.add_argument('--start', type=int, default=0)
    ap.add_argument('--timeout', default='2', help='seconds, or a list per round: 2,8,30')
    ap.add_argument('--model', action='store_true', help='train and use the ENIGMA rule model')
    ap.add_argument('--model-args', default='--rule-threshold 0.1 --rule-penalty 2')
    ap.add_argument('--chain-level', type=int, default=-1,
                    help='(18 Nov) cascade levels >= L take the chain of the goal\'s nearest proven siblings below as hints '
                         '(their proofs expanded through the proven goals they used; sibchain.py) instead of the pool')
    ap.add_argument('--chain-sibs', type=int, default=10, help='--chain-level: how many nearest proven siblings')
    ap.add_argument('--chain-max', type=int, default=100000, help='--chain-level: at most this many chain hints')
    ap.add_argument('--ratio-order', action='store_true',
                    help='(18 Nov, portfolio) order the deep queue by the yield (proofs per CPU hour) of each goal\'s next '
                         'level, estimated from built-in priors (the walls and production, notes/2026-11-18-portfolio-'
                         'review.md) worth 2 CPU hours and this round\'s results since --chain-since-row, instead of by '
                         'level (the ratio rule of optimal search); heads still go first')
    ap.add_argument('--variants-after', type=int, default=-1, metavar='P',
                    help='--variants without @L go after cascade level P (default --chain-level), still at the chain '
                         'level\'s budget and with its hints (18 Nov: 80 s variants after an 80 -> 160 s resume level)')
    ap.add_argument('--variants', default='',
                    help='(18 Nov, portfolio) levels after --chain-level, each a fresh run of that budget with one change, '
                         'tried in this order before the next level (results rows V<name>): two (two-sided chain), '
                         'unf (definitions unfolded), sub (--eqhint-subsume), sj (--set-join), k60 (60 kNN lemmas), '
                         'pool (the pool\'s hints), r2 (rule-model threshold 0.2), nom (no rule model), nopg (no parental '
                         'guidance, also not from TWEE_PG_ARGS), x (the chain\'s '
                         'hints). They keep no state, so the next level resumes the chain run\'s. NAME@L: after level L '
                         'instead, at its budget and with its hints (rows V<name>@L)')
    ap.add_argument('--flag-variants', default='', metavar='NAME=FLAGS;...',
                    help='(22 Nov, exp57: twee\'s critical-pair weights) variants that add twee flags, usable in '
                         '--variants by NAME (e.g. "lw2=--lhs-weight=2;dw0=--depth-weight=0" and --variants lw2@1)')
    ap.add_argument('--chain-since-row', type=int, default=0,
                    help='--chain-level with --cascade-continue: deep rows of the round before this row (pool-era runs) '
                         'are ignored, so those goals get a fresh chain-level run')
    ap.add_argument('--chain-records', default='',
                    help='--chain-level: a records file of sibchain.py --build (all loops; default: this loop\'s outputs)')
    ap.add_argument('--retry-knn', action='store_true',
                    help='--cascade: a change in a goal\'s kNN lemmas (--lemma-knn) since its last fresh run makes it '
                         'eligible for a fresh retry, like a new sibling context; the kNN index is rebuilt every '
                         '--knn-refresh seconds. Sets used are kept in DIR/knn_at.tsv; goals without one count as changed')
    ap.add_argument('--knn-refresh', type=float, default=1800)
    ap.add_argument('--given-extra', help='more given dirs (comma-separated) for training')
    ap.add_argument('--gen-model', help='(gen.py) hint generator: a failed run saves its context; '
                    'the resumed next level adds --gen-n generated hints')
    ap.add_argument('--gen-n', type=int, default=200)
    ap.add_argument('--gen-ctx', type=int, default=256)
    ap.add_argument('--gen-temp', type=float, default=1.0)
    ap.add_argument('--gen-python', default='/project/hintwork/venv/bin/python3')
    ap.add_argument('--gen-script', default='gen.py', help='gen.py, or gencopy.py (the copy-action model)')
    ap.add_argument('--gen-cuts', type=int, default=0, help='with --gen-model: the K most sampled equations as cuts '
                    '(proved in one --multi-goal run, then axioms of the resumed level) instead of hints')
    ap.add_argument('--gen-cut-time', type=float, default=5.0)
    ap.add_argument('--gen-cut-sep', action='store_true', help='--gen-cuts: each cut in its own run with its own kNN lemmas and rule-model goal')
    ap.add_argument('--gen-cut-min', type=int, default=1, help='a cut counts when proved after this many considered CPs')
    ap.add_argument('--model-negmax', type=int, default=400, help='negative rules per problem when training (memory)')
    ap.add_argument('--model-threads', type=int, default=8)
    ap.add_argument('--rerun-solved', action='store_true',
                    help='ENIGMA-style loop: rounds > 0 rerun the solved problems too; the shorter proof\'s given log '
                         'and hints are kept, so the next model trains on new and shorter proofs')
    ap.add_argument('--stall', type=int, default=0, help='--eqhint-stall for hinted runs')
    ap.add_argument('--model-fixed', help='MODEL,VOCAB: use this rule model in every round (no retraining)')
    ap.add_argument('--hints-extra', help='more hint dirs (comma-separated) for the kNN pool')
    ap.add_argument('--hints-from-start', action='store_true', help='use --hints-extra already in round 0')
    ap.add_argument('--resume', action='store_true',
                    help='checkpointed loop: unsolved runs dump their state and the next round resumes it with the new hints')
    ap.add_argument('-j', type=int, default=20)
    ap.add_argument('--twee', default='/project/bin/twee')
    ap.add_argument('--args', default='--no-flatten-goal')
    ap.add_argument('--pool', default='original')
    ap.add_argument('--max-hints', type=int, default=100000)
    ap.add_argument('--aux', action='store_true')
    ap.add_argument('--rerun-unhinted', action='store_true')
    ap.add_argument('--lemmas', type=int, default=0,
                    help='rounds > 0: add up to N proven sibling goals (nearest below) as axioms')
    ap.add_argument('--lemma-deps', type=float, default=0.0,
                    help='--lemma-knn, MaSh-style: also score the lemmas that the nearest proven goals\' proofs have '
                         'as steps, with this weight (lemmas.proof_deps)')
    ap.add_argument('--lemma-dep-n', type=int, default=50, help='--lemma-deps: the number of nearest proven goals')
    ap.add_argument('--lemma-ranker', default='', help='(23 Nov) --variants plr[kN][sM]: exp/lemmarank.py model path '
                    '(without .txt/.json); the kNN lemmas re-ranked by it (notes/2026-11-23-lemma-ranker.md)')
    ap.add_argument('--lemma-ranker-all', action='store_true', help='(23 Nov) with --lemma-ranker: every run\'s kNN lemmas '
                    '(all levels and kN variants; not kp, kd or the cut candidates) from the ranker once it is built')
    ap.add_argument('--lemma-ranker-mix', type=int, default=0, help='(23 Nov) --lemma-ranker-all: the similarity '
                    'list\'s top N first, then the ranker\'s best of the rest (lemmarank.Ranker.MIX)')
    ap.add_argument('--lemma-ranker-pool', type=int, default=1000, help='(23 Nov) --lemma-ranker-all: the ranker re-ranks '
                    'the similarity list\'s top N (1,000: the training lists\' length, 0.13 s per goal; plr keeps 2,000, 0.27 s)')
    ap.add_argument('--lemma-pop', type=float, default=0.0,
                    help='--lemma-knn: multiply a candidate lemma\'s similarity by 1 + POP * log(1 + its uses in proofs)')
    ap.add_argument('--lemma-uses', default='',
                    help='--lemma-pop: count uses in these loop dirs (comma list; the run\'s own goals left out) '
                         'instead of this loop\'s outputs')
    ap.add_argument('--lemma-knn', type=int, default=0,
                    help='rounds > 0: also add up to K proven goals with the same axioms (any original) most similar to the goal')
    ap.add_argument('--model-theory', action='store_true',
                    help='rule model with the ENIGMA theory block (rulemodel.py --theory; e.g. models/rm4t)')
    ap.add_argument('--lemma-after', action='store_true',
                    help='sibling lemmas are the nearest proven goals above N as well as below (all proven '
                         'before the run, so still well-founded)')
    ap.add_argument('--unfold', nargs='?', const='all', default=None, metavar='F,G,..',
                    help='substitute the problem\'s definitions (f(X1..Xn) = t) away in the axioms, lemmas, '
                         'conjecture and hints (unfold.py); only those of F, G, .. if given')
    ap.add_argument('--hint-lemma-proofs', type=float, default=0.0, metavar='F',
                    help='also use the proof steps of each kNN lemma (--lemma-knn) as hints, with score factor F')
    ap.add_argument('--hint-lemma-proof-max', type=int, default=300, metavar='M',
                    help='--hint-lemma-proofs: at most M steps from each lemma\'s proof')
    ap.add_argument('--hint-after', type=int, default=0, metavar='K',
                    help='also use the statements of the next K unsolved unit goals of the original as hints')
    ap.add_argument('--lemma-fold', type=int, default=0, metavar='K',
                    help='add up to K folded instances of each lemma axiom (unfold.lemma_fold_text)')
    ap.add_argument('--hint-axioms', default='',
                    help='K:F: also add the K most frequent pool hints that occur in >= F sibling proofs as axioms')
    ap.add_argument('--lemma-subsets', action='store_true',
                    help='--lemma-knn may also use problems whose axioms are a subset of the target\'s')
    ap.add_argument('--online', action='store_true',
                    help='each proof joins the pools (and the sibling lemmas) at once, for the runs not yet started; '
                         'goals run in goal-number order and only -j runs are queued')
    ap.add_argument('--freq-factors', default='',
                    help='pool hints by frequency: "1:0.2,4:0.05" gives hints from 1 sibling proof factor 0.2, '
                         'from 2-4 factor 0.05, the rest the default (--eqhint-factor, 0.01)')
    ap.add_argument('--wall-factor', type=float, default=5,
                    help='with --abstract-time: kill a run after FACTOR * timeout + 30 wall seconds')
    ap.add_argument('--multi', type=int, default=0,
                    help='windows of up to N consecutive unconditional goals of one original run as one '
                         'twee --multi-goal search, with all their lemmas and N times the budget')
    ap.add_argument('--cascade', default='',
                    help='T0,T1,...: frontier deepening instead of rounds (see Loop.cascade), from round --start')
    ap.add_argument('--quick', type=float, default=0, metavar='Q',
                    help='(21 Nov) --cascade with --fail-order: each goal\'s first fresh run in the round at Q seconds; a goal '
                         'that fails it gets its first T0 run after the goals never run (results rows q=1)')
    ap.add_argument('--floor-ratio', type=float, default=0, metavar='K',
                    help='(21 Nov) --mix: a class of --floor-classes gets its floor of workers only while K times its '
                         'yield (proofs per run-hour, last 300 runs) is at least the best waiting class\'s')
    ap.add_argument('--floor-ratio-until', type=float, default=0, metavar='MIN',
                    help='(22 Nov) --floor-ratio only in the first MIN minutes of the cascade (0: always)')
    ap.add_argument('--floor-classes', default='qh', metavar='CLS',
                    help='the classes --floor-ratio applies to (default qh: retries and heads)')
    ap.add_argument('--quick-near', action='store_true',
                    help='(21 Nov) --quick: in the --fail-order key, near/far before quick-failed, so a near goal\'s T0 '
                         'run after its failed quick run comes before a far goal\'s quick run')
    ap.add_argument('--retry-time', type=float, default=0, metavar='T',
                    help='(21 Nov) --cascade: the fresh L0 runs of goals that failed one before (a new context) '
                         'at T seconds instead of the first level\'s (results rows r=1; Z6: 59%% of its L0 retry '
                         'proofs within 2 s, 78%% within 3 s, while failed retries took 28.6 of its 96 CPU hours)')
    ap.add_argument('--head-time', type=float, default=0, metavar='S',
                    help='(21 Nov) --head-class: a head\'s chain-level run in class h at S abstract seconds instead of '
                         'the level\'s budget; the next level resumes it to its full budget (rows ht=1; P2O\'s failed '
                         'L1 head runs took 86.6 CPU s each, and production\'s L1 proofs replayed at 20 s kept 73%% '
                         'for 45%% of the CPU)')
    ap.add_argument('--cascade-start', type=int, default=0,
                    help='--cascade: unsolved goals count as tried up to this level in their current context')
    ap.add_argument('--retry-hints', type=float, default=0,
                    help='G: --cascade also retries goals whose hint pool grew by the factor G since their last fresh run')
    ap.add_argument('--retry-climb', action='store_true',
                    help='(24 Nov, exp78) --cascade also retries, once, a goal whose climb sketches (sketches/<goal>/ in the '
                         '--climb-hints dirs) are newer than the cascade start or its last fresh run')
    ap.add_argument('--retry-climb-hours', type=float, default=0,
                    help='--retry-climb: sketches up to this many hours before the cascade start count too (after a restart)')
    ap.add_argument('--p9-order-offset', type=int, default=0,
                    help='--p9-orders: shift the ordering index (e.g. 1: a single round runs ordering 1, not the default)')
    ap.add_argument('--line-gaps', default='',
                    help='R,F: --cascade also retries goals at most R proof lines after a proven sibling, '
                         'deepens goals at most F lines after one, and orders both by proof lines')
    ap.add_argument('--goal-lines', default='/project/hintwork/abs/goal_lines.tsv',
                    help='goal name -> line of the original proof (from AIM60k/problems/ladr)')
    ap.add_argument('--cascade-continue', action='store_true',
                    help='--cascade: a restarted round; goals count as tried at the levels its results.tsv shows')
    ap.add_argument('--cascade-was-below', action='store_true',
                    help='--cascade with --lemma-after: earlier attempts used lemmas from below only')
    ap.add_argument('--cascade-hours', type=float, default=1e9, help='--cascade: no new runs after this many hours')
    ap.add_argument('--cascade-cpu', type=float, default=10, help='--cascade: --max-cpu per abstract second of budget')
    ap.add_argument('--retry-gap', type=int, default=6,
                    help='--cascade: retry a goal with a changed context only if at most this many places after a proven sibling')
    ap.add_argument('--frontier', type=int, default=1,
                    help='--cascade: deepen goals at most this many places after a proven sibling')
    ap.add_argument('--variant-budget', type=float, default=0,
                    help='(19 Nov) --variants: the budget of the variants after the chain level (default: its own)')
    ap.add_argument('--yield-discount', type=float, default=0, metavar='N',
                    help='(20 Nov) --ratio-order: each label\'s yield estimate from its proofs and CPU discounted by '
                         'exp(-1/N) per results row (0 = cumulative). From zero the cumulative estimate keeps a member\'s '
                         'early rate (estcmp.py on Z6: cumulative -791, flat -616, discounted over 1,000 rows -557); '
                         'on production\'s rows the cumulative one is best (notes/2026-11-20-yield-discount.md)')
    ap.add_argument('--prior-weight', type=float, default=2.0, metavar='H',
                    help='--ratio-order: the weight of a label\'s prior, in CPU hours of its own runs')
    ap.add_argument('--given-scan', default='',
                    help='DIR (under loops/): check failed runs\' given rules against the unsolved unit goals; hits go to '
                         'DIR/hits.tsv with the run\'s rule log (givenmatch.py live runs them)')
    ap.add_argument('--given-keep', default='',
                    help='DIR: each failed unit-goal run\'s given rules to DIR/<goal> (the latest run), for '
                         'exp/joincheck.py --own-given')
    ap.add_argument('--climb-hints', default='',
                    help='--variants sk: climb.py directories (comma-separated) whose sketches/ and fillhints/ proof steps '
                         'join the pool of their original')
    ap.add_argument('--hl-factor', type=float, default=0.1,
                    help='--variants hl: the score factor of the kNN lemmas\' proof steps as hints')
    ap.add_argument('--pw-factor', type=float, default=0.05,
                    help='(--variants pw) ProofWatch: score factor of hints whose source proofs are not started (twee '
                         '--eqhint-watch; it moves to the hint\'s own factor, 0.01, as its best source proof completes)')
    ap.add_argument('--explore', type=float, default=0.0, metavar='H',
                    help='--ratio-order: a label with less than H CPU hours of runs in this round is estimated at no '
                         'less than the best label with H or more (each member gets measured; 0 = off)')
    ap.add_argument('--reexplore', default='', metavar='W:R',
                    help='--explore: a label that had its explore hours but less than R CPU hours among the last W CPU '
                         'hours of all runs is explored again until it has R in that window (e.g. 150:0.25)')
    ap.add_argument('--explore-labels', default='',
                    help='--explore: only these labels (comma-separated; default all)')
    ap.add_argument('--priors', default='',
                    help='--ratio-order: LABEL=YIELD,... priors in proofs per CPU hour, over the built-in ones')
    ap.add_argument('--relabel', default='',
                    help='--cascade-continue: OLD=NEW,... results labels of an earlier cascade, for rows before --relabel-until')
    ap.add_argument('--relabel-nostat', default='',
                    help='--relabel: new labels whose relabelled rows do not count in the level yields (another member)')
    ap.add_argument('--relabel-until', type=int, default=0,
                    help='--relabel: the first results row (0-based) written with this cascade\'s labels')
    # (25 Nov, exp89/exp90) --listen K: each twee run (not Prover9, unfold or resumed runs) also carries up to K of its
    # original's unsolved goals (nearest by goal number within --listen-dist, one plain equation each) as listened
    # goals; one proved there is rerun as a real goal with its proof printed (listen_credit) and recorded as this
    # loop's proof (--cascade only). Needs twee-e61m (twee-pg61l): twee-e61 would count a listened goal's proof as the
    # run's own; with it the search is the same as without (exp90: 120 listened goals +4.6% CPU in a 160 s run).
    ap.add_argument('--listen', type=int, default=0, help='runs carry up to K unsolved sibling goals as listened goals (twee-e61m)')
    ap.add_argument('--listen-dist', type=int, default=100000, help='--listen: siblings within this many goal numbers')
    ap.add_argument('--listen-class', type=int, default=0,
                    help='--listen: and up to K unsolved goals of other originals with the same axioms (lemma_goal_N translated)')
    ap.add_argument('--ab-args', default='',
                    help='(19 Nov, exp25) --cascade: an A/B test in production. The runs above the first level\'s budget '
                         '(not p9) of half the goals, by a hash of the name, get these twee arguments; their results rows '
                         'get a column ab=1 (levyield.py splits them)')
    ap.add_argument('--far-deep', type=int, default=0,
                    help='(19 Nov, exp24) --cascade: goals beyond --frontier and --line-gaps may also take the cascade\'s own '
                         'levels 1..K (their yield counted apart, as L<k>f; results rows get a column f=1)')
    ap.add_argument('--far-deep-prior', type=float, default=0.5,
                    help='--far-deep: the prior yield of those levels on far goals, in proofs per CPU hour')
    ap.add_argument('--reserve', type=int, default=3, help='--cascade: workers kept free of deepening runs')
    ap.add_argument('--give-up', type=int, default=0,
                    help='skip the rest of an original in this round after N consecutive failures (with --online: goal order)')
    ap.add_argument('--no-keep-proofs', dest='keep_proofs', action='store_false',
                    help='(20 Nov 15:03) do not queue proved runs for a rerun with the proof printed (exp/proofq.py; '
                         'by default every proved twee run is queued in DIR/proofq and its proof kept in DIR/proofs)')
    ap.add_argument('--proof-in-search', action='store_true',
                    help='(22 Nov) search runs print their proof (no --no-proof) and a proved run keeps it at once in '
                         'DIR/proofs, instead of a proofq rerun: twee reads the proof flag only after a successful '
                         'search, so the search costs the same (notes/2026-11-21-proof-cost.md). Off by default.')
    ap.add_argument('--keep-out', action='store_true', help='save each run\'s output in DIR/rN/out/<name> (for stallsim.py)')
    ap.add_argument('--p9loop', action='store_true',
                    help="Veroff's P9loop: the hint matchers of a goal's failed runs become lemmas (axioms) of its later runs")
    ap.add_argument('--p9-orders', type=int, default=1,
                    help='--p9loop: cycle through this many term orderings (KBO precedences) over a goal\'s attempts')
    ap.add_argument('--p9-parallel', type=int, default=1,
                    help='Veroff\'s Bigloop: P runs of each goal per round at once, each with its own ordering '
                         '(needs --p9-orders >= P), sharing one lemma pool (their matchers join it after the round\'s runs)')
    ap.add_argument('--p9-share', type=int, default=0,
                    help='--p9loop: also take the matchers of unconditional sibling goals at most this many places away')
    ap.add_argument('--p9-max', type=int, default=0, help='--p9loop: at most this many lemmas, the most recently derived (0 = all)')
    ap.add_argument('--init', help='import round-0 results (solved.tsv and hints) of another loop dir')
    ap.add_argument('--pass-every', type=float, default=0, metavar='S',
                    help='--cascade: the full scheduling pass at most every S seconds, the lists it made used up '
                         'in between (from zero on 51,784 goals the pass took 75%% of the main thread)')
    ap.add_argument('--mix', type=float, default=0,
                    help='--cascade: near retries, goals beyond the retry gaps (also never run) and deeper levels '
                         'each keep this share of the workers while they have waiting goals; the other slots go to '
                         'the kind with the most proofs per run second lately (with --far-retry; from zero on '
                         '51,784 goals the near retries took every slot and 12,998 goals never ran, REPORT 2as)')
    ap.add_argument('--knn-drift', type=int, default=0, metavar='M',
                    help='(22 Nov) with --knn-ctx: count, per goal, the proofs since its last fresh run that score above its '
                         '--lemma-knn-th kNN lemma (about how many of its kNN lemmas are new); M or more is a new context, '
                         'and the retry class (--retry-class) goes by the count, most first (results rows kd=N)')
    ap.add_argument('--knn-drift-after', type=float, default=0, metavar='MIN',
                    help='(22 Nov) with --knn-drift: the count admits goals to the retry class only after MIN minutes '
                         '(it is kept from the start; a kNN hit admits a goal at any time, as with --knn-ctx alone)')
    ap.add_argument('--knn-drift-order-after', type=float, default=0, metavar='MIN',
                    help='(22 Nov) with --knn-drift: the retry class goes by the count only after MIN minutes; before, '
                         'in the usual order (with --knn-drift-after MIN as well, the drift starts at MIN altogether)')
    ap.add_argument('--knn-ctx', type=int, default=0, metavar='K',
                    help='(21 Nov) --retry-knn with --fail-order: a goal one of whose proofs new since the last kNN '
                         'rebuild would enter the top K of its kNN lemmas counts as having a new context (retried '
                         'fresh); before, only sibling changes and hint pool growth did (Z6: 56%% of the late proofs '
                         'whose last lemma was a kNN lemma came over 10 minutes after it)')
    ap.add_argument('--head-class', action='store_true',
                    help='(21 Nov) --mix: heads (the goal right after a proven sibling) whose next own cascade level is '
                         'L1 in their current context are a mix class of their own (h), run at L1, nearest first, '
                         'with the --mix share and their own yield (Z6 ran L1 16 times in 8 hours; 875 of its 1,120 '
                         'unsolved heads at the end were proved by production)')
    ap.add_argument('--retry-class', action='store_true',
                    help='(20 Nov) --mix with --fail-order: goals that failed before in the round and have a new '
                         'context are their own class (q) beside the goals never failed (r), with the --mix share '
                         'and the yield of their own, instead of all coming after every first run (Z6: the first '
                         'runs ended at about 150 minutes, then such retries proved 47%%, the last first runs 3%%)')
    ap.add_argument('--fail-order', action='store_true',
                    help='--cascade without --sched-model: the fresh (T0) runs in one list, goals with the fewest '
                         'failed fresh runs in the round first, then those within the retry gaps, then the nearest '
                         '(with --far-retry also the goals beyond the gaps; a first run proved 51%% in Z1\'s second '
                         'hour, a repeat 4-6%%, REPORT 2as)')
    ap.add_argument('--lean-states', action='store_true',
                    help='--cascade: a fresh run of a goal that may not deepen now (beyond --frontier and the '
                         'line gap, not a head) keeps no state (with twee-e43, which keeps none for a proved goal)')
    ap.add_argument('--no-fresh-states', action='store_true',
                    help='--cascade: no fresh run keeps a state; a goal\'s first deeper level starts over with its '
                         'full budget (the deeper levels keep theirs)')
    ap.add_argument('--orig-rate', action='store_true',
                    help='--cascade: within --fail-order\'s failure counts, and within each deeper level, goals of '
                         'originals whose recent runs of that kind proved most go first (in bins of 0.1; Z4 after '
                         '30,000 runs: the top fifth of fresh runs by this rate proved 50%%, the rest 10%%, AUC 0.84; '
                         'production\'s 80 s resumes 29%% against 12%%)')
    ap.add_argument('--fail-reset', action='store_true',
                    help='--fail-order: a goal\'s failures count from the last change of the nearest proven goal '
                         'below it (Z1 after 30 min: a repeat after such a change proved 13.1%%, 62 an hour, '
                         'otherwise 5.2%%, 23 an hour; far first runs in Z4\'s second hour 8-12%%)')
    ap.add_argument('--far-retry', action='store_true',
                    help='--cascade: slots with nothing else to run retry goals beyond the retry gaps '
                         '(fresh at T0, nearest first) when their context or pool changed')
    ap.add_argument('--fresh-first', action='store_true',
                    help='--cascade-continue: goals without a T0 (fresh) run in the round get one first')
    ap.add_argument('--sync', type=float, default=0,
                    help='--cascade: every S seconds, take in the proofs other processes appended to '
                         'solved.tsv (after writing hints/NAME), e.g. climb.py --live or merge.py')
    ap.add_argument('--sched-model',
                    help='--cascade: order the fresh runs by this model\'s predicted success '
                         '(schedmodel.py train), any distance; below --sched-pmin they wait for --far-retry')
    ap.add_argument('--sched-retrain', type=int, default=0,
                    help='--sched-model: retrain the model on the replayed and new fresh runs every N fresh runs')
    ap.add_argument('--sched-recent', type=int, default=0,
                    help='--sched-retrain: on the last N fresh runs only (0 = all of rounds 3 on)')
    ap.add_argument('--sched-max-lgap', type=int, default=10**6,
                    help='--sched-model: goals farther than this (proof lines) from a proof below go '
                         'after the resumes (ABb: 700 lines away 6/132 proved)')
    ap.add_argument('--head-first', action='store_true',
                    help='--cascade: tail heads (the goal after the last proven goal of an original) '
                         'deepen first, up to the levels below --head-only-from')
    ap.add_argument('--head-only-from', type=int, default=0,
                    help='--head-first: only tail heads go to levels >= L (e.g. 3 with --cascade 10,80,320,1280)')
    ap.add_argument('--sweep-first', action='store_true',
                    help='--sched-model: goals never run in this round get their fresh run first, in goal order '
                         '(from zero the model alone starves originals without proofs)')
    ap.add_argument('--sched-pmin-auto', type=int, default=0, metavar='W',
                    help='--sched-model: set --sched-pmin online from the last W fresh runs and W resumes: '
                         'the predicted success at which a fresh run pays as well per wall second as a resume')
    ap.add_argument('--sched-pmin', type=float, default=0.06,
                    help='--sched-model: fresh runs predicted below this go after the resumes (default 0.06: '
                         'an L1 resume proves ~17%% in 3x the time of a fresh run)')
    return ap

def init_dir(a):
    if a.init and not os.path.exists(os.path.join(a.dir, 'solved.tsv')):
        import shutil
        os.makedirs(os.path.join(a.dir, 'hints'), exist_ok=True)
        with open(os.path.join(a.dir, 'solved.tsv'), 'w') as f:
            for l in open(os.path.join(a.init, 'solved.tsv')):
                if l.split('\t')[1] == '0':
                    f.write(l)
                    n = l.split('\t')[0]
                    shutil.copy(os.path.join(a.init, 'hints', n), os.path.join(a.dir, 'hints', n))

def main():
    a = make_parser().parse_args()
    if a.listen and not any(x in a.twee for x in ('e61m', 'pg61l')):
        sys.exit(f'--listen needs twee-e61m (--twee /project/bin/twee-pg61l), not {a.twee}: another twee counts a '
                 'listened goal\'s proof as the run\'s own')
    if a.listen and not a.cascade:
        sys.exit('--listen records listened proofs in --cascade only')
    init_dir(a)
    lp = Loop(a)
    with open(os.path.join(a.dir, 'config.json'), 'w') as f:
        json.dump(vars(a), f, indent=1)
    if a.cascade:
        lp.cascade()
        return
    for r in range(a.start, a.start + a.rounds):
        if lp.round(r) == 0 and r > 0 and not a.p9loop and not a.resume:
            break   # (--p9loop and --resume runs change between rounds even without new proofs)

if __name__ == '__main__':
    main()
