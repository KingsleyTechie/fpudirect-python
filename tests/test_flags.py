# SPDX-License-Identifier: MIT
"""Hardware exception flags expose faults that Python floats pass silently."""

from __future__ import annotations

import math

import pytest

import fpudirect as fd
from fpudirect import Flag


def test_overflow_in_multiplication_is_silent_in_python_but_flagged() -> None:
    big = float("1e200")
    result = big * big
    assert math.isinf(result)
    assert Flag.OVERFLOW in fd.sse_flags()
    assert fd.error_raised()


def test_underflow_is_flagged() -> None:
    tiny = float("1e-200")
    assert tiny * tiny == 0.0
    assert Flag.UNDERFLOW in fd.flags()
    assert not fd.error_raised()  # underflow is not counted as an error


def test_constant_folded_by_the_compiler_raises_nothing_at_run_time() -> None:
    def folded() -> float:
        return 1e-200 * 1e-200  # computed when this function was compiled

    fd.clear_flags()
    assert folded() == 0.0
    assert Flag.UNDERFLOW not in fd.flags()


def test_python_checks_division_before_the_hardware_sees_it() -> None:
    zero = float("0")
    with pytest.raises(ZeroDivisionError):
        _ = 1.0 / zero
    assert Flag.DIVIDE_BY_ZERO not in fd.flags()
    assert math.isinf(fd.div(1.0, zero))
    assert Flag.DIVIDE_BY_ZERO in fd.flags()


def test_invalid_operation_is_flagged() -> None:
    assert math.isnan(fd.div(0.0, 0.0))
    assert Flag.INVALID in fd.sse_flags()


def test_x87_flags_are_separate_from_sse_flags() -> None:
    assert math.isnan(fd.x87_sqrt(-4.0))
    assert Flag.INVALID in fd.x87_flags()
    assert Flag.INVALID not in fd.sse_flags()
    fd.clear_flags()
    assert fd.x87_flags() == Flag(0)


def test_numpy_clears_the_flags_at_every_array_operation() -> None:
    """Documented interaction: use numpy.errstate, not the raw flags, around NumPy code."""
    np = pytest.importorskip("numpy")
    a = np.array([1.0, 2.0])
    b = np.array([0.0, 1.0])
    with np.errstate(all="ignore"):
        fd.clear_flags()
        _ = a / b
        assert Flag.DIVIDE_BY_ZERO in fd.flags()  # visible right after the ufunc ...
        _ = a + a
        assert Flag.DIVIDE_BY_ZERO not in fd.flags()  # ... and erased by the next one


def test_reserved_mxcsr_bits_are_rejected() -> None:
    with pytest.raises(ValueError, match="reserved"):
        fd.set_mxcsr(0x10000)
