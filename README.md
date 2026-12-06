# fpudirect

[![CI](https://github.com/KingsleyTechie/fpudirect-python/actions/workflows/ci.yml/badge.svg)](https://github.com/KingsleyTechie/fpudirect-python/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)
![Platform](https://img.shields.io/badge/platform-linux--x86__64-lightgrey)
![Typed](https://img.shields.io/badge/typing-typed-informational)

**Direct access to the x86-64 floating point unit from Python — IEEE 754
exception flags, directed rounding, guaranteed interval arithmetic and x87
extended precision — with no C compiler and no dependencies.**

Every Python `float` is computed by the processor's SSE unit, but Python never
shows you the flags that record overflow or invalid operations, never lets you
round up or down, and never uses the 80-bit x87 registers. `fpudirect` reaches
those features by running 22 small, reviewed machine-code routines from
executable memory through `ctypes`.

```python
import fpudirect as fd

# 1. Python returns inf silently for an overflowing product. The hardware knows.
fd.clear_flags()
ratio = likelihood * scale * scale
if fd.error_raised():
    print("flags:", fd.flags())            # Flag.OVERFLOW|INEXACT

# 2. A guaranteed enclosure of the exact value of a clinical formula.
crcl = (140 - fd.Interval.point(age)) * weight / (fd.Interval.point(72) * creatinine)
print(crcl)                                # [52.309488692232044, 52.30948869223207]

# 3. Directed rounding for a block of code.
with fd.rounding(fd.RoundingMode.UP):
    upper = fd.div(dose, volume)
```

---

## Contents

- [Why](#why)
- [Installation](#installation)
- [Usage](#usage)
- [How it works](#how-it-works)
- [What the measurements say](#what-the-measurements-say)
- [Rules you must know](#rules-you-must-know)
- [API reference](#api-reference)
- [Development](#development)
- [Reproducing the paper](#reproducing-the-paper)
- [Citing](#citing)

## Why

| You need | Standard Python | fpudirect |
|---|---|---|
| Know that a product overflowed or underflowed | not possible (silent `inf` / `0.0`) | `fd.flags()`, `fd.error_raised()` |
| A result *guaranteed* to contain the exact value | `fractions` (exact, slow, no `sqrt`) | `fd.Interval` (hardware rounding, `sqrt` included) |
| Round up, down or toward zero | not possible | `fd.rounding(mode)` |
| Reproduce legacy 80-bit `long double` / FORTRAN results | not possible | `fd.x87_sum`, `fd.x87_variance` |

Accurate sums and variances do **not** need special hardware: use
`math.fsum`, `numpy.sum` and `numpy.var` — see the measurements below.

## Installation

```bash
pip install git+https://github.com/KingsleyTechie/fpudirect-python.git
```

Requirements: Python 3.10+, Linux on x86-64. No compiler, no runtime
dependencies. `fd.is_supported()` returns `False` on other platforms and every
other function raises `UnsupportedPlatformError`.

## Usage

### Exception flags

```python
fd.clear_flags()
for r in records:
    r.score = r.a * r.b * r.c              # plain Python floats
if fd.error_raised():                      # INVALID, DIVIDE_BY_ZERO or OVERFLOW
    quarantine(records)
```

Python itself raises `ZeroDivisionError` for `x / 0.0` and `ValueError` for
`math.sqrt(-1)`, so the flags add most value for **overflow and underflow in
multiplication**, which Python passes silently. With **NumPy arrays use
`numpy.errstate`** instead: NumPy clears the hardware flags at the start of
every array operation, so a flag raised by one ufunc is gone after the next.

### Interval arithmetic

```python
from fpudirect import Interval

x = Interval.from_decimal("0.1")           # narrowest interval containing decimal 0.1
y = Interval(1.5, 2.5)
z = ((x + y) * y / 3).sqrt()
z.lo, z.hi, z.width, 2.0 in z
```

`Interval` supports `+ - * /` (with numbers on either side), unary minus and
`sqrt()`. Each bound is produced by one machine instruction under directed
rounding, so the enclosure is guaranteed; the test suite checks it against
`fractions.Fraction` on thousands of random cases.

### Extended precision

```python
fd.x87_sum(values)         # 64-bit significand accumulator, rounded once
fd.x87_variance(values)    # legacy one-pass formula in 80-bit registers
```

Both accept a NumPy `float64` array, `array.array('d')`, any C-contiguous
float64 buffer, or a sequence of floats.

Runnable examples are in [`examples/`](examples).

## How it works

```
asm/*.asm ──nasm──▶ flat binaries ──tools/build_kernels.py──▶ kernels.json (hex + SHA-256)
                                                                    │ (package data)
                                                                    ▼
                        verify digests ─▶ mmap(RW) ─▶ copy ─▶ mprotect(RX) ─▶ ctypes.CFUNCTYPE
```

- Each routine is a System V AMD64 leaf function written in NASM: no system
  calls, red zone only, x87 stack balanced, control words restored.
- Digests are checked before anything is mapped; the page is never writable
  and executable at the same time.
- On AVX processors the scalar operations use VEX-encoded twins to avoid the
  SSE/AVX transition penalty that AVX code (NumPy, Numba) can otherwise cause.
- See [`docs/design.md`](docs/design.md) for details.

## What the measurements say

From the accompanying paper (CPython 3.13, NumPy 2.5, Numba 0.68, Intel Xeon
2.1 GHz); full tables in [`docs/results.md`](docs/results.md).

| Experiment | Result |
|---|---|
| Sum of 10⁷ × 0.1 mL | Python loop 1,383,191 ulp · x87 748 ulp · `sum()`, `math.fsum`, `numpy.sum` 0 ulp |
| One-pass variance, κ = 10¹⁶ | double 150 · x87 0.022 · `numpy.var` 2 × 10⁻¹⁶ |
| Interval bounds, CPython interpreter | 100 % valid (75 % if the mode is merely switched for the whole formula) |
| Interval bounds, Numba with Python operators | **14.0 %** valid — LLVM merges operations across mode changes |
| Interval bounds, Numba with machine-code operations | 100 % valid |
| `math.exp`, `math.sin`, NumPy transcendental functions under directed rounding | not valid bounds (0–98 %) |
| FSIN near multiples of π | up to 6 × 10¹⁴ ulp error |
| Cost of one call | math.fabs 54 ns · Numba 140 ns · cffi 209 ns · ctypes ≈ 350 ns |

## Rules you must know

1. **Do not print floats inside a `rounding()` block.** CPython's float→string
   conversion assumes round-to-nearest.
2. **Constants are folded at compile time.** `1.0 / 3.0` in source is computed
   when the module is compiled and ignores the run-time mode; `eval` folds
   under the mode in force when it compiles.
3. **Compilers ignore the mode.** In Numba (or any JIT), perform rounded
   operations through `fd.add/sub/mul/div/sqrt` or `Interval`, never with
   operators.
4. **Only `+ - * / sqrt` give valid directed bounds.** `math.exp`, `math.sin`
   and NumPy's transcendental functions do not honour the mode reliably.
5. **MXCSR is per thread.** On Linux a thread inherits the mode of the thread
   that creates it; threads created earlier keep their own.
6. **NumPy owns the flags** during array operations — use `numpy.errstate`.
7. **Never use `x87_sin` / `x87_sqrt` results** for real computations.

## API reference

| Function | Purpose |
|---|---|
| `clear_flags()`, `flags()`, `sse_flags()`, `x87_flags()`, `error_raised()` | sticky IEEE 754 flags (`Flag` enum, `ERRORS` mask) |
| `rounding(mode)`, `rounding_mode()`, `set_rounding_mode(mode)` | rounding control (`RoundingMode`) |
| `add`, `sub`, `mul`, `div`, `sqrt` | one correctly rounded instruction in the current mode |
| `Interval` | outward-rounded interval arithmetic |
| `x87_sum`, `x87_variance`, `sse_sum` | array reductions in machine code |
| `x87_sin`, `x87_sqrt` | raw x87 instructions (study only) |
| `get_mxcsr`, `set_mxcsr`, `x87_status_word` | raw registers |
| `is_supported`, `uses_avx`, `nop` | introspection and timing |

All functions are fully typed (`py.typed`).

## Development

```bash
pip install -e ".[dev]"
pytest                    # unit tests + doctests
ruff check . && ruff format --check . && mypy
python tools/build_kernels.py   # only after editing asm/ (needs nasm)
```

See [CONTRIBUTING.md](CONTRIBUTING.md).

## Reproducing the paper

[`paper/`](paper) holds the frozen code and raw results of the paper;
`paper/run.sh` regenerates them in about two minutes.

## Citing

See [`CITATION.cff`](CITATION.cff):

> C. B. Ndeekor and N. K. Ugwumba. *Reaching the Floating Point Unit from
> Python: Executable Memory, ctypes and Numba for Extended Precision, Rounding
> Control and Exception Detection in Medical Computation.* Department of
> Computer Science, University of Port Harcourt, 2026.

A companion library for Java: [fpudirect-java](https://github.com/KingsleyTechie/fpudirect-java).

## License

[MIT](LICENSE) © 2026 Clement Barisua Ndeekor and Nnaemeka Kingsley Ugwumba
