# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Clement Barisua Ndeekor and Nnaemeka Kingsley Ugwumba
"""Direct access to the x86-64 floating point unit from Python.

Python floats are computed by the processor's SSE unit, but Python never shows
you its IEEE 754 exception flags, never lets you choose the rounding mode and
never uses the 80-bit x87 registers. ``fpudirect`` provides those features by
running a small set of reviewed machine-code routines from executable memory
through :mod:`ctypes`. No C compiler is needed.

Quick start::

    import fpudirect as fd

    fd.clear_flags()
    risk = weight / height ** 2 * big_factor        # Python may silently give inf
    if fd.error_raised():
        print("hardware flags:", fd.flags())

    with fd.rounding(fd.RoundingMode.UP):
        upper = fd.div(dose, volume)

    bound = (140 - fd.Interval.point(age)) * weight / (fd.Interval.point(72) * scr)

Linux on x86-64 only. See https://github.com/KingsleyTechie/fpudirect-python.
"""

from ._core import (
    ERRORS,
    Flag,
    RoundingMode,
    add,
    clear_flags,
    div,
    error_raised,
    flags,
    get_mxcsr,
    is_supported,
    mul,
    nop,
    rounding,
    rounding_mode,
    set_mxcsr,
    set_rounding_mode,
    sqrt,
    sse_flags,
    sse_sum,
    sub,
    uses_avx,
    x87_flags,
    x87_sin,
    x87_sqrt,
    x87_status_word,
    x87_sum,
    x87_variance,
)
from ._loader import UnsupportedPlatformError
from .interval import Interval

__version__ = "1.0.0"

__all__ = [
    "ERRORS",
    "Flag",
    "Interval",
    "RoundingMode",
    "UnsupportedPlatformError",
    "__version__",
    "add",
    "clear_flags",
    "div",
    "error_raised",
    "flags",
    "get_mxcsr",
    "is_supported",
    "mul",
    "nop",
    "rounding",
    "rounding_mode",
    "set_mxcsr",
    "set_rounding_mode",
    "sqrt",
    "sse_flags",
    "sse_sum",
    "sub",
    "uses_avx",
    "x87_flags",
    "x87_sin",
    "x87_sqrt",
    "x87_status_word",
    "x87_sum",
    "x87_variance",
]
