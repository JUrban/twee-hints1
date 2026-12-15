#!/bin/bash
# (15 Dec, exp113; notes/2026-12-15-queue-renorm-long.md) exp107's final (nslm_to_aa1 1335, the 2,400 s CPU cap) twice at
# once, with --progress 5 (a PROGRESS line every 5 abstract s: cps, rules, queue, cpu, t_queue t_inter t_goals t_hints):
# P as production (GHCRTS -M12g -F1.25, the twee-pg61l wrapper's setting), Q also --cp-renormalise-threshold 1000 (the queue
# never renormalised). Where does a long final's CPU go, and what does renormalising cost it?
S=/home/mptp/.config/fc1dev/scratch/gc107b; D=/home/mptp/.config/fc1dev/scratch/gc113
cd /project/hintwork
CMD=$(cat $S/cmd)
echo "started $(date '+%d %T')" > $D/run.log
GHCRTS="-M12g -F1.25 -s$D/P.rts" nice -n 5 /usr/bin/time -v -o $D/P.time bash -c "exec $CMD --progress 5" > $D/P.out 2>&1 &
GHCRTS="-M12g -F1.25 -s$D/Q.rts" nice -n 5 /usr/bin/time -v -o $D/Q.time bash -c "exec $CMD --progress 5 --cp-renormalise-threshold 1000" > $D/Q.out 2>&1 &
wait
echo "ended $(date '+%d %T')" >> $D/run.log
