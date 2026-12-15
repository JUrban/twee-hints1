#!/bin/bash
# (15 Dec, exp114; notes/2026-12-15-queue-renorm-long.md) twee-e61w (e61v + --inter-cost, branch e61-cost) on exp107's final
# (nslm_to_aa1 1335, --max-cpu 2400), with --progress 5, GHCRTS -M12g -F1.25 as production:
# R: --inter-cost 0.015 (an interreduction pass charged 0.015 critical pairs per active: exp113's 0.59 s per pass at about
# 50k actives against 799 us a considered pair), S: R + --queue-cost 0.016 (13 us a queued pair per renormalisation).
# Compared with exp113's P (production: both free). BIN: the binary (default /project/bin/twee-e61w).
S0=/home/mptp/.config/fc1dev/scratch/gc107b; D=/home/mptp/.config/fc1dev/scratch/gc114; BIN=${BIN:-/project/bin/twee-e61w}
cd /project/hintwork
CMD=$(cat $S0/cmd | sed "s|^/project/bin/twee-e61v |$BIN |")
echo "$CMD" | grep -q "^$BIN " || { echo "binary not replaced"; exit 1; }
echo "started $(date '+%d %T')" > $D/run.log
GHCRTS="-M12g -F1.25 -s$D/R.rts" nice -n 5 /usr/bin/time -v -o $D/R.time bash -c "exec $CMD --progress 5 --inter-cost 0.015" > $D/R.out 2>&1 &
GHCRTS="-M12g -F1.25 -s$D/S.rts" nice -n 5 /usr/bin/time -v -o $D/S.time bash -c "exec $CMD --progress 5 --inter-cost 0.015 --queue-cost 0.016" > $D/S.out 2>&1 &
wait
echo "ended $(date '+%d %T')" >> $D/run.log
