# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Clement Barisua Ndeekor and Nnaemeka Kingsley Ugwumba
"""Exception flags, rounding control, opaque operations and x87 reductions."""

from __future__ import annotations

import ctypes
import enum
import functools
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from typing import Any

from . import _loader

__all__ = [
    "ERRORS",
    "Flag",
    "RoundingMode",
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

_FLAG_BITS = 0x3F
_RC_SHIFT = 13
_RC_MASK = 0b11 << _RC_SHIFT
_MXCSR_RESERVED = 0xFFFF0000


class Flag(enum.Flag):
    """IEEE 754 exception flags, in the bit layout shared by MXCSR and the x87 status word.

    The flags are *sticky*: once raised they stay set until :func:`clear_flags`.
    """

    INVALID = 1 << 0
    DENORMAL = 1 << 1
    DIVIDE_BY_ZERO = 1 << 2
    OVERFLOW = 1 << 3
    UNDERFLOW = 1 << 4
    INEXACT = 1 << 5


#: Flags that usually indicate a defect in the data or the computation.
ERRORS = Flag.INVALID | Flag.DIVIDE_BY_ZERO | Flag.OVERFLOW


class RoundingMode(enum.IntEnum):
    """IEEE 754 rounding-direction attributes, as encoded in MXCSR bits 13 and 14."""

    NEAREST = 0
    DOWN = 1
    UP = 2
    TOWARD_ZERO = 3


@functools.lru_cache(maxsize=1)
def _k() -> _loader.Kernels:
    return _loader.load()


def is_supported() -> bool:
    """True if the routines can be loaded on this machine (Linux on x86-64)."""
    if not _loader.platform_supported():
        return False
    try:
        _k()
    except Exception:  # noqa: BLE001 - any loading failure means "not supported"
        return False
    return True


def uses_avx() -> bool:
    """True if the VEX-encoded (AVX) variants of the scalar routines are in use."""
    return _k().avx


# ---------------------------------------------------------------- registers


def get_mxcsr() -> int:
    """Raw value of the MXCSR register of the calling thread."""
    return int(_k()["get_mxcsr"]())


def set_mxcsr(value: int) -> None:
    """Writes MXCSR. Bits 16 to 31 are reserved and must be zero (the CPU would fault)."""
    if value & _MXCSR_RESERVED or value < 0:
        raise ValueError(f"reserved MXCSR bits set: {value:#x}")
    _k()["set_mxcsr"](value)


def x87_status_word() -> int:
    """Raw value of the x87 status word."""
    return int(_k()["x87_status"]())


# -------------------------------------------------------------------- flags


def clear_flags() -> None:
    """Clears the exception flags of both MXCSR and the x87 status word."""
    set_mxcsr(get_mxcsr() & ~_FLAG_BITS)
    _k()["x87_clear"]()


def sse_flags() -> Flag:
    """Flags raised by SSE arithmetic, which performs every Python float operation."""
    return Flag(get_mxcsr() & _FLAG_BITS)


def x87_flags() -> Flag:
    """Flags raised by the x87 routines of this package."""
    return Flag(x87_status_word() & _FLAG_BITS)


def flags() -> Flag:
    """Union of :func:`sse_flags` and :func:`x87_flags`."""
    return sse_flags() | x87_flags()


def error_raised() -> bool:
    """True if invalid, divide-by-zero or overflow was raised since :func:`clear_flags`."""
    return bool(flags() & ERRORS)


# ------------------------------------------------------------ rounding mode


def rounding_mode() -> RoundingMode:
    """The rounding mode in force for the calling thread."""
    return RoundingMode((get_mxcsr() & _RC_MASK) >> _RC_SHIFT)


def set_rounding_mode(mode: RoundingMode) -> None:
    """Sets the rounding mode of the calling thread. Prefer :func:`rounding`."""
    set_mxcsr((get_mxcsr() & ~_RC_MASK) | (RoundingMode(mode) << _RC_SHIFT))


@contextmanager
def rounding(mode: RoundingMode) -> Iterator[RoundingMode]:
    """Runs a block under ``mode`` and restores the previous mode on exit, even on error.

    Do not format or print floats inside the block: CPython's float-to-string
    conversion assumes round-to-nearest and may print a wrong last digit.
    """
    previous = rounding_mode()
    set_rounding_mode(mode)
    try:
        yield previous
    finally:
        set_rounding_mode(previous)


# ------------------------------------------------------- opaque operations


def add(a: float, b: float) -> float:
    """``a + b`` rounded in the current mode by one machine instruction."""
    return float(_k().scalar("add")(a, b))


def sub(a: float, b: float) -> float:
    """``a - b`` rounded in the current mode by one machine instruction."""
    return float(_k().scalar("sub")(a, b))


def mul(a: float, b: float) -> float:
    """``a * b`` rounded in the current mode by one machine instruction."""
    return float(_k().scalar("mul")(a, b))


def div(a: float, b: float) -> float:
    """``a / b`` rounded in the current mode; ``inf`` or ``nan`` instead of an exception."""
    return float(_k().scalar("div")(a, b))


def sqrt(x: float) -> float:
    """Square root (SQRTSD), correctly rounded in the current mode; ``nan`` for x < 0."""
    return float(_k().scalar("sqrt")(x))


def nop(x: float) -> float:
    """Calls an empty routine and returns ``x``; useful only to time the call path."""
    return float(_k()["nop_ret"](x))


# ------------------------------------------------------------ x87 routines


def _as_doubles(values: Any) -> tuple[Any, int, Any]:
    """Returns (pointer, count, keepalive) for any buffer of float64 or a sequence of floats."""
    try:
        view = memoryview(values)
    except TypeError:
        arr = (ctypes.c_double * len(values))(*values)
        return ctypes.cast(arr, ctypes.POINTER(ctypes.c_double)), len(values), arr
    if view.format not in ("d", "<d", "=d") or not view.c_contiguous:
        raise TypeError("expected a C-contiguous buffer of float64 (e.g. numpy.float64 array)")
    n = view.nbytes // 8
    if n == 0:
        return ctypes.POINTER(ctypes.c_double)(), 0, None
    if view.readonly:
        arr = (ctypes.c_double * n).from_buffer_copy(view)
    else:
        arr = (ctypes.c_double * n).from_buffer(view)
    return ctypes.cast(arr, ctypes.POINTER(ctypes.c_double)), n, (arr, view)


def x87_sum(values: Sequence[float] | Any) -> float:
    """Sum accumulated in an 80-bit x87 register (64-bit significand), rounded once.

    Accepts a NumPy ``float64`` array, ``array.array('d')``, any C-contiguous
    float64 buffer, or a sequence of floats. For new code ``math.fsum`` or
    ``numpy.sum`` are as accurate or better; this routine reproduces legacy
    extended-precision results.
    """
    ptr, n, _keep = _as_doubles(values)
    return float(_k()["x87_sum"](ptr, n))


def sse_sum(values: Sequence[float] | Any) -> float:
    """Naive left-to-right binary64 sum in machine code; reference for :func:`x87_sum`."""
    ptr, n, _keep = _as_doubles(values)
    return float(_k().scalar("sum")(ptr, n))


def x87_variance(values: Sequence[float] | Any) -> float:
    """Textbook one-pass sample variance with 80-bit accumulators.

    Reproduces legacy behaviour; for new code use ``statistics.variance`` or
    ``numpy.var(ddof=1)``, which are far more accurate for offset data.
    """
    ptr, n, _keep = _as_doubles(values)
    if n < 2:
        raise ValueError("variance needs at least two values")
    return float(_k()["x87_var"](ptr, n))


def x87_sin(x: float) -> float:
    """Hardware FSIN. **Inaccurate** near multiples of pi (errors above 1e14 ulp). Study only."""
    return float(_k()["x87_fsin"](x))


def x87_sqrt(x: float) -> float:
    """Hardware FSQRT then store to double (double rounding; ~2.3e-4 of results differ)."""
    return float(_k()["x87_fsqrt"](x))
