#!/bin/bash
# (29 Nov 22:30, the user: "yes, delete them and widen the hourly loop") prune2: prune.sh over every loop dir, not
# loops/UL alone: exp/prunestates.py --do without --only-ul (a dir no running process names and with no state file
# written for 7 days loses its states, except a resumed proof's input when no dir printed a proof of the goal).
# (29 Nov, the user: "yes, do all three") prune.sh: hourly maintenance, so the space the one-off pruning freed does not fill
# again: every ${EVERY:-3600} s (the first run after one period), exp/prunestates.py --do (the saved twee
# states of goals production has solved, kept when the input of a resumed proof without a printed one) and
# exp/prunecond.py --do (cond/PLNL problem files of failed runs, all but the newest 3 cycles of each sweep).
# notes/2026-11-29-prune-states.md. Log: loops/PRUNE.log. Stops when loops/PRUNE.stop exists.
cd /project/hintwork
echo "prune start $(date '+%d %T') pid $$" >> loops/PRUNE.log
while [ ! -e loops/PRUNE.stop ]; do
  t0=$(date +%s)
  while [ $(( $(date +%s) - t0 )) -lt ${EVERY:-3600} ] && [ ! -e loops/PRUNE.stop ]; do sleep 30; done
  [ -e loops/PRUNE.stop ] && break
  echo "$(date '+%d %T') $(python3 /project/twee/hints/exp/prunestates.py --do 2>&1 | grep -v '^keep' | tail -1)" >> loops/PRUNE.log
  echo "$(date '+%d %T') $(python3 /project/twee/hints/exp/prunecond.py --do 2>&1 | tail -1)" >> loops/PRUNE.log
done
echo "prune stop $(date '+%d %T')" >> loops/PRUNE.log
