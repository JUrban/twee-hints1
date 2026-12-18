#!/usr/bin/env python3
"""(15 Dec, exp113) finalsnap.py OUTDIR [POLL]: keep each climber final's inputs, so a final that proves can be replayed
under a twee variant (climb.py deletes a final's problem and hints files after the run; of the rung's 22 proved finals
since 7 Dec none can be replayed exactly). Run from /project/hintwork.

Every POLL s (default 30): each twee process of mine whose args name a loops/<DIR>/tmp/<goal>.l.p (a final; sketches are
.s<k>.p etc.), or a plain <goal>.p with --max-cpu 5200 (a final with no listened goals, 18 Dec) and not seen before (by PID): copy every loops/... file its args name into OUTDIR/<DIR>/<goal>.<pid>/ and
write args.txt (the args with those paths replaced by the copies' names) and meta.txt (pid, start epoch, ppid). Stops
when OUTDIR/STOP exists."""
import os, shutil, sys, time
out = sys.argv[1]; poll = float(sys.argv[2]) if len(sys.argv) > 2 else 30.0
seen = set(); boot = time.time() - float(open('/proc/uptime').read().split()[0]); hz = os.sysconf('SC_CLK_TCK')
def log(m):
    with open(os.path.join(out, 'log'), 'a') as f:
        f.write(time.strftime('%d %H:%M:%S ') + m + '\n')
os.makedirs(out, exist_ok=True); log(f'start, every {poll:g} s')
while not os.path.exists(os.path.join(out, 'STOP')):
    for p in os.listdir('/proc'):
        if not p.isdigit() or int(p) in seen:
            continue
        try:
            if os.stat('/proc/' + p).st_uid != os.getuid():
                continue
            a = open(f'/proc/{p}/cmdline', 'rb').read().split(b'\0')[:-1]
            st = open(f'/proc/{p}/stat').read().rsplit(')', 1)[1].split()
        except OSError:
            continue
        a = [x.decode(errors='replace') for x in a]
        if not a or 'twee' not in os.path.basename(a[0]):
            continue
        fin = [x for x in a if x.startswith('loops/') and '/tmp/' in x and x.endswith('.l.p')]
        # (18 Dec) a final with no listened goals runs on <goal>.p (lraa2a 100's proved final, unsnapped): also take a
        # plain <goal>.p (one dot: not a sketch's .s<k>.p) with the finals' --max-cpu 5200 (not production's runs)
        if not fin and '--max-cpu' in a and a.index('--max-cpu') + 1 < len(a) and a[a.index('--max-cpu') + 1] in ('5200', '5200.0'):
            fin = [x for x in a if x.startswith('loops/') and '/tmp/' in x and x.endswith('.p') and os.path.basename(x).count('.') == 1]
        if not fin:
            continue
        seen.add(int(p))
        d, g = fin[0].split('/')[1], os.path.basename(fin[0]).rsplit('.l.p', 1)[0] if fin[0].endswith('.l.p') else os.path.basename(fin[0])[:-len('.p')]
        t0 = boot + int(st[19]) / hz
        dst = os.path.join(out, d, f'{g}.{p}')
        try:
            os.makedirs(dst)
            new = []
            for x in a:
                if x.startswith('loops/') and os.path.isfile(x):
                    shutil.copy(x, os.path.join(dst, os.path.basename(x))); new.append(os.path.basename(x))
                else:
                    new.append(x)
            with open(os.path.join(dst, 'args.txt'), 'w') as f:
                f.write('\n'.join(new) + '\n')
            with open(os.path.join(dst, 'meta.txt'), 'w') as f:
                f.write(f'pid {p}\nppid {st[1]}\nstart {t0:.0f} {time.strftime("%d %H:%M:%S", time.localtime(t0))}\n')
            log(f'{d} {g} pid {p}')
        except OSError as e:
            log(f'{d} {g} pid {p}: {e}')
    time.sleep(poll)
log('stop')
