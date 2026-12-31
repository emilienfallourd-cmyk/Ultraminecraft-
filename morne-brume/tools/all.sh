#!/bin/bash
# fabrique toutes les especes (3 en parallele)
export NUMBA_NUM_THREADS=2; L=${1:-/tmp}; shift; printf '%s\n' "${@:-trex tricera brachio para stego ankylo spino utah galli compso ptera}" | tr ' ' '\n' | xargs -P3 -I{} sh -c "python bake.py {} > $L/{}.txt 2>&1; tail -n1 $L/{}.txt"
