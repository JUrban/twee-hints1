#!/bin/bash
# exp107b (13 Dec): one climber final (nslm_to_aa1 1335, the 21:24 restart's problem and hints) under two GHC GC settings, 2,400 s CPU each
D=/home/mptp/.config/fc1dev/scratch/gc107b
cd /project/hintwork
CMD=$(cat $D/cmd)
GHCRTS="-M12g -s$D/A.rts" nice -n 5 /usr/bin/time -v -o $D/A.time bash -c "exec $CMD" > $D/A.out 2>&1 &
GHCRTS="-M12g -c -s$D/B.rts" nice -n 5 /usr/bin/time -v -o $D/B.time bash -c "exec $CMD" > $D/B.out 2>&1 &
wait
