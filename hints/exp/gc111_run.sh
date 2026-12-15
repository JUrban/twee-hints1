#!/bin/bash
# exp111 (15 Dec, notes/2026-12-15-nonmoving-gc.md): GHC's non-moving collector (-xn) against -F1.25 (the wrapper's setting
# since 13 Dec) on exp107b/c's final (nslm_to_aa1 1335, 2,400 s CPU cap, same command), side by side at nice 5: peak RSS
# (/usr/bin/time -v), GHC -s statistics, given-clause lines for the search. Out: ~/.config/fc1dev/scratch/gc111.
S=/home/mptp/.config/fc1dev/scratch/gc107b; D=/home/mptp/.config/fc1dev/scratch/gc111
cd /project/hintwork
CMD=$(cat $S/cmd)
GHCRTS="-M12g -F1.25 -s$D/Dp.rts" nice -n 5 /usr/bin/time -v -o $D/Dp.time bash -c "exec $CMD" > $D/Dp.out 2>&1 &
GHCRTS="-M12g -xn -s$D/E.rts" nice -n 5 /usr/bin/time -v -o $D/E.time bash -c "exec $CMD" > $D/E.out 2>&1 &
echo "started $(date '+%d %T')"
wait
echo "ended $(date '+%d %T')"
