#!/bin/bash
# exp107c (13 Dec): the same final (nslm_to_aa1 1335) with GHC -F1.5 (C) and -F1.25 (D), 2,400 s CPU cap, after the climber's
# 21:24 batch ends (memory)
D=/home/mptp/.config/fc1dev/scratch/gc107b
cd /project/hintwork
for k in 2892882 2892884 2892885 2892974 2893184; do tail --pid=$k -f /dev/null; done
echo "batch ended $(date '+%d %T')"
CMD=$(cat $D/cmd)
GHCRTS="-M12g -F1.5 -s$D/C.rts" nice -n 5 /usr/bin/time -v -o $D/C.time bash -c "exec $CMD" > $D/C.out 2>&1 &
GHCRTS="-M12g -F1.25 -s$D/D.rts" nice -n 5 /usr/bin/time -v -o $D/D.time bash -c "exec $CMD" > $D/D.out 2>&1 &
echo "started $(date '+%d %T')"
wait
echo "ended $(date '+%d %T')"
