#!/bin/bash
# (16 Dec, exp115's overrun check; notes/2026-12-15-queue-renorm-long.md) stallgdb.sh SNAPDIR CMDFILE OUT [EVERY [START]]
# Where does a stalled twee step spend its CPU? perf gets no samples in this sandbox and ptrace_scope 1 lets gdb trace only
# its own children, so: rerun CMDFILE's command (a replaysnap .cmd, here without --quiet so the rules are printed) as gdb's
# child in SNAPDIR with GHCRTS -M12g -F1.25; after START seconds, every EVERY seconds (defaults 60, 0) send the twee SIGUSR1,
# which gdb stops on (not passed on; "noprint" would imply "nostop"); gdb prints the PC and the first 200 words of the Haskell stack (GHC keeps
# Sp in %rbp on x86-64; return frames are local labels, so exp/stallsyms.py resolves them offline by nm -n), then continues. Out: OUT (twee's output),
# OUT.gdb (the samples), OUT.cmd. Ends with the twee run (or kill the gdb PID in OUT.pid).
SNAP=$1; CMDF=$2; OUT=$(realpath -m "$3"); EVERY=${4:-60}; START=${5:-0}
[ -e "$OUT" ] && { echo "$OUT exists"; exit 1; }
sed 's/ --quiet / /' "$CMDF" > "$OUT.cmd"
cat > "$OUT.gdbinit" <<'EOF'
set pagination off
set confirm off
set debuginfod enabled off
handle SIGUSR1 stop print nopass
handle SIGVTALRM nostop noprint pass
handle SIGALRM nostop noprint pass
handle SIGPIPE nostop noprint pass
define sample
  echo ==SAMPLE\n
  printf "PC %p\n", $pc
  set $i = 0
  while $i < 200
    printf "S %d %p\n", $i, *((void **) $rbp + $i)
    set $i = $i + 1
  end
end
define samples
  while 1
    sample
    continue
  end
end
EOF
cd "$SNAP" || exit 1
read -r BIN ARGS < "$OUT.cmd"
GHCRTS="-M12g -F1.25" nice -n 5 gdb -batch -x "$OUT.gdbinit" -ex "run $ARGS > $OUT 2>&1" \
  -ex "samples" $BIN > "$OUT.gdb" 2>&1 &
G=$!
echo $G > "$OUT.pid"
T0=$(date +%s)
until [ $(date +%s) -ge $((T0 + 10)) ]; do sleep 1; done
TW=$(ps -o pid=,ppid= -u $(id -u) | awk -v g=$G '$2==g {print $1}')
echo "gdb $G twee $TW $(date '+%d %T')" >> "$OUT.gdb.log"
until [ $(date +%s) -ge $((T0 + START)) ] || ! kill -0 $G 2>/dev/null; do sleep 5; done
while kill -0 $G 2>/dev/null; do
  kill -USR1 $TW 2>/dev/null
  echo "signal $(date '+%T') cpu $(ps -o times= -p $TW 2>/dev/null)" >> "$OUT.gdb.log"
  T1=$(date +%s)
  until [ $(date +%s) -ge $((T1 + EVERY)) ] || ! kill -0 $G 2>/dev/null; do sleep 2; done
done
echo "ended $(date '+%d %T')" >> "$OUT.gdb.log"
