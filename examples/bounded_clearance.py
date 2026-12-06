# SPDX-License-Identifier: MIT
"""Creatinine clearance (Cockcroft-Gault) with a guaranteed enclosure of the exact value.

python examples/bounded_clearance.py
"""

from __future__ import annotations

from dataclasses import dataclass

from fpudirect import Interval


@dataclass(frozen=True)
class Patient:
    id: str
    age: float
    weight_kg: float
    creatinine_mg_dl: float
    female: bool


def clearance(p: Patient) -> Interval:
    crcl = (140 - Interval.point(p.age)) * p.weight_kg / (Interval.point(72) * p.creatinine_mg_dl)
    # 0.85 has no exact binary representation: enclose the decimal constant itself.
    return crcl * Interval.from_decimal("0.85") if p.female else crcl


def main() -> None:
    patients = [
        Patient("P-001", 67, 58.3, 1.13, True),
        Patient("P-002", 45, 82.7, 0.91, False),
        Patient("P-003", 83, 49.9, 1.87, True),
    ]
    print(f"{'id':<6} {'lower (mL/min)':>22} {'upper (mL/min)':>22} {'width':>10}")
    for p in patients:
        c = clearance(p)
        print(f"{p.id:<6} {c.lo:>22.17g} {c.hi:>22.17g} {c.width:>10.2e}")


if __name__ == "__main__":
    main()
