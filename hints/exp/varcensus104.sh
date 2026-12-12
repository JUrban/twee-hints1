#!/bin/bash
# exp104b (12 Dec): does --max-term-vars 16 ever fire in plain runs of unsolved goals? Each goal of SAMPLE runs plain
# (no hints) with twee-e61m and with twee-e61v --max-term-vars 16 to MAXCPS critical pairs; identical output = never fired.
# Usage: bash exp/varcensus104.sh SAMPLE OUTDIR MAXCPS PAR   (run from /project/hintwork)
SAMPLE=$1; OUT=$2; MAXCPS=$3; PAR=$4
ARGS="--abstract-time 2000 --quiet --no-proof --conditional-encoding fresh --ground-joining-branch-limit 100 --max-cps $MAXCPS --max-cpu 1800"
run() { g=$1; b=$2; shift 2
  /usr/bin/time -f "%U %M" -o $OUT/$g.$b.time env GHCRTS=-M4g /project/bin/twee-$b /project/AIM60k/problems/tptp/$g.p $ARGS "$@" > $OUT/$g.$b.txt 2>&1; }
export -f run; export OUT ARGS
{ for g in $(cat $SAMPLE); do echo "$g e61m"; echo "$g e61v --max-term-vars 16"; done; } | xargs -P $PAR -L 1 bash -c 'run "$@"' _
