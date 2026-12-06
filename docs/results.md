# Measured results

Summary of the paper's measurements. Raw data: [`paper/results/`](../paper/results).
Environment: CPython 3.13.18, NumPy 2.5.3, Numba 0.68.1, cffi 2.1.1, Intel Xeon
2.1 GHz with AVX-512, Linux x86-64.

## Summation of 10,000,000 infusion increments of 0.1 mL

Error in ulp of the correctly rounded sum (`math.fsum`).

| Route | Error (ulp) | ns / value |
|---|---:|---:|
| Python `for` loop | 1,383,191 | 16.78 |
| built-in `sum()` (compensated since 3.12) | 0 | 6.05 |
| `math.fsum` | 0 | 8.73 |
| `numpy.sum` (pairwise) | 0 | 0.96 |
| Numba loop | 1,383,191 | 1.20 |
| ctypes, C `double` | 1,383,191 | 1.19 |
| ctypes, C `long double` (x87) | 748 | 1.33 |
| cffi, C `long double` (x87) | 748 | 1.31 |
| machine code, SSE2 | 1,383,191 | 1.16 |
| machine code, x87 | 748 | 1.32 |

## Variance vs condition number κ = mean² / variance (10⁵ values)

| κ | one pass, double | one pass, x87 | Welford (Numba) | `numpy.var` |
|---|---:|---:|---:|---:|
| 10⁰ | 5.5e-15 | 2.0e-17 | 1.2e-14 | 2.0e-17 |
| 10⁶ | 9.8e-09 | 2.7e-12 | 5.0e-15 | 3.5e-17 |
| 10¹² | 1.7e-02 | 7.1e-07 | 5.6e-12 | 3.9e-17 |
| 10¹⁶ | 1.5e+02 | 2.2e-02 | 1.3e-09 | 2.3e-16 |

## Directed rounding: Cockcroft–Gault creatinine clearance

| Execution | Method | Valid enclosures |
|---|---|---:|
| CPython interpreter | mode switched for the whole formula | 1,500 / 2,000 (75.0 %) |
| CPython interpreter | interval rules | 2,000 / 2,000 (100 %) |
| Numba | interval rules, Python operators | 1,122 / 8,000 (14.0 %) |
| Numba | interval rules, machine-code operations | 8,000 / 8,000 (100 %) |

## Do library functions follow the rounding mode? (2,000 arguments)

| Function | Python: valid bounds | NumPy: valid bounds |
|---|---:|---:|
| `x * 1.1`, `x / 3` | 100 % | 100 % |
| `sqrt` | 100 % | 100 % |
| `exp` | 98.5 % | 0 % |
| `log` | 100 % | 0 % |
| `sin` | 0 % | 0 % |
| `x ** 0.75` | 98.4 % | 0 % |

## Faults: what Python returns and what the hardware records

| Case | Python float | Flags | NumPy | Flags |
|---|---|---|---|---|
| height / 0 | `ZeroDivisionError` | none | `inf` | divide by zero |
| 0 / 0 | `ZeroDivisionError` | none | `nan` | invalid |
| 1e200 × 1e200 | `inf` (silent) | overflow | `inf` | overflow |
| 1e-200 × 1e-200 | `0.0` (silent) | underflow | `0.0` | underflow |
| same, two literals | `0.0` | none (folded) | — | — |
| `sqrt(-4)` | `ValueError` | invalid | `nan` | invalid |
| `exp(1000)` | `OverflowError` | overflow | `inf` | overflow |

## Hardware instructions

FSIN: median error 1.9 × 10¹¹ ulp and maximum 6.1 × 10¹⁴ ulp at the doubles
nearest to kπ, k = 1…400; `math.sin` ≤ 0.5 ulp. FSQRT stored to double differed
from `math.sqrt` in 232 of 1,000,000 cases (double rounding).

## Cost of one call from Python

| Path | ns / call |
|---|---:|
| `math.fabs` (built-in) | 54 |
| Numba-compiled function | 140 |
| cffi ABI mode | 209 |
| ctypes, machine code | 348 |
| ctypes, shared library | 354 |
