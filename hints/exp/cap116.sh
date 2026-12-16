#!/bin/bash
# exp116 (16 Dec, notes/2026-12-16-term-size.md): --max-term-size 300 against 916's size divergence (rules of 22,861 to
# 82,801 characters just before its stall; real proof steps have sides of KBO size 103 at most, exp/termsize116.py).
# From finalsnap snapshots by exp/replaysnap.py (GHCRTS -M12g -F1.25, the climber's command), nice 5:
#   916cap: 916's final + --progress 5 --max-term-size 300 (rs115/916.prog was the same without the cap: stuck at 770,034)
#   606cap: 606's proved final + --max-term-size 300 (rs115/606.same without: THM at 2,075,937): same given sequence?
#   three NO finals to 150,000 critical pairs, with and without the cap: byte-identical outputs?
O=/home/mptp/.config/fc1dev/scratch/rs116; F=/project/hintwork/finalsnap/CLS71; R="python3 -I /project/twee/hints/exp/replaysnap.py"
mkdir "$O" || exit 1
cd /project/hintwork
echo "started $(date '+%d %T')" > $O/run.log
nice -n 5 $R $F/nsmr_to_aa1__goal_916.3463464 $O/916cap --add="--progress 5 --max-term-size 300" > $O/916cap.rc 2>&1 &
nice -n 5 $R $F/aK2_eq_aK3_l__goal_606.3451453 $O/606cap --add="--max-term-size 300" > $O/606cap.rc 2>&1 &
for s in nsmr_to_aa1__goal_884.3478476 mbol_to_nil3__goal_659.3477472 aK2_eq_aK3_1243__goal_411.3476207; do
  g=${s%%__goal_*}_${s#*__goal_}; g=${g%.*}
  nice -n 5 $R $F/$s $O/$g.base --add="--max-cps 150000" > $O/$g.base.rc 2>&1 &
  nice -n 5 $R $F/$s $O/$g.cap --add="--max-cps 150000 --max-term-size 300" > $O/$g.cap.rc 2>&1 &
done
wait
echo "ended $(date '+%d %T')" >> $O/run.log
