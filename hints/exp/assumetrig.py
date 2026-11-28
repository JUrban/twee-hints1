"""assumetrig.py CTX OUT [--dirs /project/hintwork/loops/CLS71,/project/hintwork/loops/CLQ83] [--tried FILE] [--targets]

(28 Nov, the user: "yes, add the trigger") A climber's sketch run proves its target T with assumptions: unproved goals
(sibling goals, kNN goals of other originals) and theory conjectures. DIR/used.tsv keeps every label such a proof
used (lemma_goal_J, lemma_knn_I_<goal>, assume_*, true_*), and from 24 Nov each assume_* label's source goal and 1
for a proof of a weakened goal (not one of T). Once every assumption's source goal is proved, the sketch is a proof
of T from proved goals. For each target not in CTX (one goal per line, first column: loops/UL/solved.tsv at the
cycle's start) with such a sketch this lists the goals to add as lemmas (the assumptions' source goals and the lemma
goals the proof used, all in CTX; another original's goal only when that original's axioms are a subset of T's) and
the sketches' hint files (DIR/sketches/T/<tag>), for exp/condprove.py --lemmas-file / --hints-map; the union over
T's ready sketches. Not used: sketches that used a true_ lemma (a climber's fill lemma, not a goal), an assumption
with no source goal (assume_thy_*, assume_law_*, assume_gen_*), a lemma_ label that names no goal, rows of the old
3-column format (before 24 Nov: no source goals, no weakened flag), weakened-goal proofs.

A target whose lemma set is the same as in an earlier cycle (TRIED, default OUT's dir/tried.tsv) is left out, so it
gets one run per new set. --targets: CTX's goals are targets too (a test: CTX with the targets taken out). Writes
OUT.only (targets), OUT.lemmas (target, comma goals), OUT.hmap (target, comma files), OUT.waiting (target, the
unproved assumption goals of its sketches that need fewest), appends to TRIED, prints the counts."""
import collections, os, re, sys
sys.path.insert(0, '/project/twee/hints')
import lemmas
a = sys.argv[1:]
def opt(k, d):
    global a
    if k in a:
        i = a.index(k); v = a[i + 1]; a = a[:i] + a[i + 2:]; return v
    return d
DIRS = [x for x in opt('--dirs', '/project/hintwork/loops/CLS71,/project/hintwork/loops/CLQ83').split(',') if x]
TRIED = opt('--tried', '')
TARGETS = '--targets' in a
a = [x for x in a if x != '--targets']
CTX, OUT = a
TRIED = TRIED or os.path.join(os.path.dirname(os.path.abspath(OUT)), 'tried.tsv')
C = {l.split()[0] for l in open(CTX) if l.strip()}
ONLY = None
if TARGETS:   # (the test) the targets are the goals listed in OUT.targets, treated as unsolved
    ONLY = {l.strip() for l in open(OUT + '.targets') if l.strip()}
    C -= ONLY
tag_re = re.compile(r'(r\d+)?s\d+')
why = collections.Counter(); rows = 0
ready = collections.defaultdict(set); hf = collections.defaultdict(list); wait = {}
for d in DIRS:
    for l in open(os.path.join(d, 'used.tsv')):
        w = l.rstrip('\n').split('\t')
        if len(w) < 5 or not tag_re.fullmatch(w[1]):
            continue
        t = w[0]
        if t in C or (ONLY is not None and t not in ONLY):
            continue
        if w[4] != '0':
            continue
        rows += 1
        o = lemmas.split(t)[0]
        smap = dict(x.split('=', 1) for x in w[3].split(',') if '=' in x)
        L, bad = set(), None
        for n in w[2].split(','):
            if not n:
                continue
            if n.startswith('assume_'):
                s_ = smap.get(n) or (f'{o}__goal_{n[12:]}' if n.startswith('assume_goal_') else '-')
                if '__goal_' not in s_:
                    bad = 'an assumption with no source goal'; break
                L.add(s_)
            elif n.startswith('true_'):
                bad = 'a fill lemma (true_)'; break
            elif n.startswith('lemma_'):
                m = re.fullmatch(r'lemma_goal_(\d+)', n) or re.fullmatch(r'lemma_knn_\d+_(.+__goal_\d+)', n)
                if not m:
                    bad = 'a lemma label with no goal'; break
                L.add(f'{o}__goal_{m[1]}' if n.startswith('lemma_goal_') else m[1])
        if bad is None and any(lemmas.split(x)[0] != o and not lemmas.axiom_set(x) <= lemmas.axiom_set(t) for x in L):
            bad = "another original's goal with axioms not in the target's"
        if bad:
            why[bad] += 1; continue
        miss = sorted(x for x in L if x not in C)
        if miss:
            why['waiting: an assumption not proved yet'] += 1
            if t not in wait or len(miss) < len(wait[t]):
                wait[t] = miss
            continue
        why['ready'] += 1
        ready[t] |= L
        p = os.path.join(d, 'sketches', t, w[1])
        if os.path.exists(p) and p not in hf[t]:
            hf[t].append(p)
tried = set()
if os.path.exists(TRIED):
    tried = {l.rstrip('\n') for l in open(TRIED)}
new = []
for t in sorted(ready):
    key = f'{t}\t{",".join(sorted(ready[t]))}'
    if key not in tried:
        new.append(t)
with open(OUT + '.only', 'w') as f:
    f.writelines(f'{t}\n' for t in new)
with open(OUT + '.lemmas', 'w') as f:
    f.writelines(f'{t}\t{",".join(sorted(ready[t]))}\n' for t in new)
with open(OUT + '.hmap', 'w') as f:
    f.writelines(f'{t}\t{",".join(hf[t])}\n' for t in new if hf[t])
with open(OUT + '.waiting', 'w') as f:
    f.writelines(f'{t}\t{",".join(m)}\n' for t, m in sorted(wait.items()) if t not in ready)
if not TARGETS:
    with open(TRIED, 'a') as f:
        f.writelines(f'{t}\t{",".join(sorted(ready[t]))}\n' for t in new)
nw = sum(1 for t in wait if t not in ready)
print(f'assumetrig: {rows} sketch proofs of unsolved targets; ready {len(ready)} targets ({len(new)} new), '
      f'waiting {nw} targets (on {len({x for t, m in wait.items() if t not in ready for x in m})} goals); '
      + '; '.join(f'{k} {v}' for k, v in why.most_common()), flush=True)
