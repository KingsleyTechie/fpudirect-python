# Paper artifact (frozen)

This directory contains the code **exactly as used** for the paper

> C. B. Ndeekor and N. K. Ugwumba. *Reaching the Floating Point Unit from
> Python: Executable Memory, ctypes and Numba for Extended Precision, Rounding
> Control and Exception Detection in Medical Computation.* University of Port
> Harcourt, 2026.

It is kept unchanged so the published numbers can be reproduced; new code
should use the `fpudirect` package in `src/`. (The original loader maps a
read-write-execute page; the package uses write-xor-execute.)

| File | Content |
|---|---|
| `fpu_direct.py` | the original loader used for all measurements |
| `kernels.json` | the 12 routines used by the paper |
| `experiments_py.py` | Q1, Q2 and Q4 to Q6: summation, variance, rounding, flags, FSIN, call cost |
| `numba_interval.py` | interval enclosures under Numba |
| `library_rounding.py` | do `math` and NumPy functions honour the rounding mode? |
| `flag_monitor_py.py` | batch monitoring case study (1,000,000 records) |
| `make_sin_reference.py` | 300-bit sine references, shared with the Java paper |
| `native/fpumed.c` | small C library for the ctypes and cffi comparisons |
| `results/` | raw CSV and JSON output as reported in the paper |

## Reproduce

```bash
pip install -r paper/requirements.txt
paper/run.sh          # about two minutes on Linux x86-64 with GCC
```

Timings differ between machines; accuracy results are deterministic.
