# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Clement Barisua Ndeekor and Nnaemeka Kingsley Ugwumba
"""Interval arithmetic with hardware directed rounding."""

from __future__ import annotations

import math
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from typing import TypeAlias

from . import _core
from ._core import RoundingMode

__all__ = ["Interval"]

Number: TypeAlias = "float | int"
_Term = tuple[str, float, float]


@dataclass(frozen=True, slots=True)
class Interval:
    """A closed interval ``[lo, hi]`` of floats with outward-rounded arithmetic.

    The result of every operation is guaranteed to contain the exact real result
    for all real arguments inside the operands. Lower bounds are computed with the
    hardware rounding toward negative infinity and upper bounds toward positive
    infinity. Every rounded operation is a single machine instruction executed
    through :mod:`fpudirect`, so the guarantee does not depend on the Python
    implementation: it also holds where a JIT (PyPy, Numba) would reorder ``+``,
    ``-``, ``*`` and ``/``.

    Example:
        >>> from fpudirect import Interval
        >>> crcl = (140 - Interval.point(67)) * 58.3 / (Interval.point(72) * 1.13)
        >>> crcl.lo <= 52.30948869223205 <= crcl.hi
        True
    """

    lo: float
    hi: float

    def __post_init__(self) -> None:
        if not (math.isfinite(self.lo) and math.isfinite(self.hi)):
            raise ValueError(f"interval endpoints must be finite: [{self.lo}, {self.hi}]")
        if self.lo > self.hi:
            raise ValueError(f"lo > hi: [{self.lo}, {self.hi}]")

    # ------------------------------------------------------------ constructors

    @classmethod
    def point(cls, x: Number) -> Interval:
        """The degenerate interval ``[x, x]``; ``x`` must be exactly representable."""
        f = float(x)
        if Fraction(f) != Fraction(x):
            raise ValueError(f"{x!r} is not exactly representable; use Interval.from_decimal")
        return cls(f, f)

    @classmethod
    def from_decimal(cls, text: str) -> Interval:
        """The narrowest interval containing a decimal number, e.g. ``"0.1"``."""
        exact = Fraction(Decimal(text))
        d = float(exact)
        if Fraction(d) == exact:
            return cls(d, d)
        if Fraction(d) < exact:
            return cls(d, math.nextafter(d, math.inf))
        return cls(math.nextafter(d, -math.inf), d)

    @staticmethod
    def _coerce(o: Interval | Number) -> Interval:
        return o if isinstance(o, Interval) else Interval.point(o)

    # -------------------------------------------------------------- queries

    def __contains__(self, x: Number) -> bool:
        return self.lo <= x <= self.hi

    @property
    def width(self) -> float:
        """``hi - lo`` rounded upward."""
        with _core.rounding(RoundingMode.UP):
            return _core.sub(self.hi, self.lo)

    @property
    def mid(self) -> float:
        """A point inside the interval, near its centre."""
        return self.lo + (self.hi - self.lo) / 2

    # ----------------------------------------------------------- arithmetic

    @staticmethod
    def _outward(lows: list[_Term], highs: list[_Term]) -> Interval:
        ops = {"add": _core.add, "sub": _core.sub, "mul": _core.mul, "div": _core.div}
        with _core.rounding(RoundingMode.DOWN):
            lo = min(ops[op](a, b) for op, a, b in lows)
        with _core.rounding(RoundingMode.UP):
            hi = max(ops[op](a, b) for op, a, b in highs)
        return Interval(lo, hi)

    def __add__(self, other: Interval | Number) -> Interval:
        o = self._coerce(other)
        return Interval._outward([("add", self.lo, o.lo)], [("add", self.hi, o.hi)])

    __radd__ = __add__

    def __sub__(self, other: Interval | Number) -> Interval:
        o = self._coerce(other)
        return Interval._outward([("sub", self.lo, o.hi)], [("sub", self.hi, o.lo)])

    def __rsub__(self, other: Number) -> Interval:
        return self._coerce(other) - self

    def __mul__(self, other: Interval | Number) -> Interval:
        o = self._coerce(other)
        pairs = [(self.lo, o.lo), (self.lo, o.hi), (self.hi, o.lo), (self.hi, o.hi)]
        terms = [("mul", a, b) for a, b in pairs]
        return Interval._outward(terms, terms)

    __rmul__ = __mul__

    def __truediv__(self, other: Interval | Number) -> Interval:
        o = self._coerce(other)
        if o.lo <= 0.0 <= o.hi:
            raise ZeroDivisionError(f"divisor interval contains zero: {o}")
        pairs = [(self.lo, o.lo), (self.lo, o.hi), (self.hi, o.lo), (self.hi, o.hi)]
        terms = [("div", a, b) for a, b in pairs]
        return Interval._outward(terms, terms)

    def __rtruediv__(self, other: Number) -> Interval:
        return self._coerce(other) / self

    def __neg__(self) -> Interval:
        return Interval(-self.hi, -self.lo)

    def sqrt(self) -> Interval:
        """Interval square root; raises ``ValueError`` for negative values."""
        if self.lo < 0:
            raise ValueError(f"square root of an interval with negative values: {self}")
        with _core.rounding(RoundingMode.DOWN):
            lo = _core.sqrt(self.lo)
        with _core.rounding(RoundingMode.UP):
            hi = _core.sqrt(self.hi)
        return Interval(lo, hi)

    def __str__(self) -> str:
        return f"[{self.lo!r}, {self.hi!r}]"
