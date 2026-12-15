#!/usr/bin/env python3
"""(15 Dec, exp115) replaysnap.py SNAPDIR OUT [--add "ARGS"] [--drop "ARGS"] [--cpu S]: rerun a climber final from its
finalsnap.py copy (SNAPDIR = finalsnap/<DIR>/<goal>.<pid>: args.txt and the copied input files), from inside SNAPDIR so the
copied names resolve, with GHCRTS -M12g -F1.25 (the twee-pg61l wrapper's setting). --drop removes each listed option with
its value (or a flag alone), --add appends ARGS (write --add="--x 1", --drop="--x": argparse takes a bare value starting
with -- for an option); --cpu S replaces --max-cpu. Writes OUT (twee's output), OUT.time
(/usr/bin/time -v) and OUT.cmd. The exp115 pair: a proof in the extra-args arm is replayed with --drop
"--cp-renormalise-threshold"; one in the other arm with --add "--cp-renormalise-threshold 1000"."""
import argparse, os, shlex, subprocess
ap = argparse.ArgumentParser()
ap.add_argument('snap'); ap.add_argument('out')
ap.add_argument('--add', default=''); ap.add_argument('--drop', default=''); ap.add_argument('--cpu', type=float)
a = ap.parse_args()
args = [l.rstrip('\n') for l in open(os.path.join(a.snap, 'args.txt')) if l.rstrip('\n')]
drop = set(a.drop.split())
out = [args[0]]; i = 1
while i < len(args):
    x = args[i]
    if x in drop or (x == '--max-cpu' and a.cpu):
        # an option's value is the next word unless that is another option
        i += 2 if i + 1 < len(args) and not args[i + 1].startswith('--') else 1
        continue
    out.append(x); i += 1
if a.cpu:
    out += ['--max-cpu', str(a.cpu)]
out += a.add.split()
outp = os.path.abspath(a.out)
open(outp + '.cmd', 'w').write(' '.join(shlex.quote(x) for x in out) + '\n')
env = dict(os.environ, GHCRTS='-M12g -F1.25')
with open(outp, 'w') as f:
    r = subprocess.run(['/usr/bin/time', '-v', '-o', outp + '.time'] + out, cwd=a.snap, stdout=f, stderr=subprocess.STDOUT, env=env)
print(f'rc {r.returncode}: ' + ' '.join(l.strip() for l in open(outp, errors='replace') if l.startswith(('RESULT', 'WORK', 'CPULIMIT'))))
