#!/usr/bin/env bash
# Reproduces every Python result of the paper
#   "Reaching the Floating Point Unit from Python" (Ndeekor and Ugwumba, 2026).
# Frozen artifact. Requires Linux x86-64, Python 3.13, GCC and the packages in
# requirements.txt. Run from anywhere; results are written to paper/results/.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p results
gcc -O2 -fPIC -shared -o native/libfpumed.so native/fpumed.c -lm
python3 make_sin_reference.py
python3 experiments_py.py
python3 numba_interval.py
python3 library_rounding.py
python3 flag_monitor_py.py
echo "results written to $(pwd)/results"
