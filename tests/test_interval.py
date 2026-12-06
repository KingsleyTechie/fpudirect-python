# SPDX-License-Identifier: MIT
"""Interval arithmetic is checked against exact rational arithmetic."""

from __future__ import annotations

import math
import random
from decimal import Decimal, getcontext
from fractions import Fraction

import pytest

from fpudirect import Interval, RoundingMode, rounding, rounding_mode


def encloses(i: Interval, exact: Fraction) -> bool:
    return Fraction(i.lo) <= exact <= Fraction(i.hi)


def random_double(rng: random.Random) -> float:
    return (rng.random() - 0.5) * 10.0 ** rng.randint(-6, 6)


def test_basic_operations_enclose_the_exact_result() -> None:
    rng = random.Random(1)
    for _ in range(5_000):
        a, b = random_double(rng), random_double(rng)
        if b == 0:
            continue
        x, y = Interval.point(a), Interval.point(b)
        fa, fb = Fraction(a), Fraction(b)
        assert encloses(x + y, fa + fb)
        assert encloses(x - y, fa - fb)
        assert encloses(x * y, fa * fb)
        assert encloses(x / y, fa / fb)


def test_sqrt_encloses_the_exact_root() -> None:
    getcontext().prec = 80
    rng = random.Random(2)
    for _ in range(2_000):
        a = rng.random() * 1e6
        s = Interval.point(a).sqrt()
        root = Fraction(Decimal(a).sqrt())
        assert encloses(s, root) or abs(Fraction(s.hi) - root) < Fraction(1, 10**60)
        assert s.hi == s.lo or math.nextafter(s.lo, math.inf) == s.hi


def test_cockcroft_gault_enclosure() -> None:
    rng = random.Random(7)
    for _ in range(2_000):
        age = float(rng.randint(18, 94))
        wt = round(rng.gauss(72, 15), 1)
        scr = round(math.exp(rng.gauss(0, 0.35)), 2)
        if wt < 35 or scr < 0.3:
            continue
        crcl = (140 - Interval.point(age)) * wt / (Interval.point(72) * scr)
        exact = (140 - Fraction(age)) * Fraction(wt) / (72 * Fraction(scr))
        assert encloses(crcl, exact)


def test_mixed_operands_and_reflected_operators() -> None:
    x = Interval(1.0, 2.0)
    assert 1 + x == x + 1 == Interval(2.0, 3.0)
    assert 10 - x == Interval(8.0, 9.0)
    assert 2 * x == Interval(2.0, 4.0)
    assert 4 / Interval(1.0, 2.0) == Interval(2.0, 4.0)
    assert -x == Interval(-2.0, -1.0)
    assert x * Interval(-3.0, 4.0) == Interval(-6.0, 8.0)


def test_decimal_literal_is_enclosed() -> None:
    tenth = Interval.from_decimal("0.1")
    assert encloses(tenth, Fraction(1, 10))
    assert math.nextafter(tenth.lo, math.inf) == tenth.hi
    assert Interval.from_decimal("0.5") == Interval.point(0.5)


def test_invalid_operations_are_rejected() -> None:
    with pytest.raises(ZeroDivisionError):
        _ = Interval.point(1.0) / Interval(-1.0, 1.0)
    with pytest.raises(ValueError):
        Interval(-1.0, 4.0).sqrt()
    with pytest.raises(ValueError):
        Interval(2.0, 1.0)
    with pytest.raises(ValueError):
        Interval.point(math.nan)
    with pytest.raises(ValueError):
        Interval.point(2**60 + 1)  # not exactly representable


def test_operations_restore_the_callers_mode() -> None:
    with rounding(RoundingMode.TOWARD_ZERO):
        _ = Interval.point(1.0) / 3
        assert rounding_mode() is RoundingMode.TOWARD_ZERO
