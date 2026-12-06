# SPDX-License-Identifier: MIT
"""Summing ten million 0.1 mL infusion increments five ways.

python examples/extended_precision_sum.py      (needs numpy)
"""

from __future__ import annotations

import math
from fractions import Fraction

import numpy as np

import fpudirect as fd


def report(name: str, value: float, exact: Fraction) -> None:
    ulps = abs(Fraction(value) - exact) / Fraction(math.ulp(float(exact)))
    print(f"{name:<34} {value!r:<22} error = {float(ulps):>13,.1f} ulp")


def main() -> None:
    values = np.full(10_000_000, 0.1)
    exact = Fraction(0.1) * len(values)
    report("naive left-to-right (machine code)", fd.sse_sum(values), exact)
    report("x87 80-bit accumulator", fd.x87_sum(values), exact)
    report("numpy.sum (pairwise)", float(values.sum()), exact)
    report("math.fsum (exact, then rounded)", math.fsum(values), exact)


if __name__ == "__main__":
    main()
