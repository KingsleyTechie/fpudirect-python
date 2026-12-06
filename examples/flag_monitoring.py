# SPDX-License-Identifier: MIT
"""Batch monitoring with the hardware exception flags.

Python raises for division by zero, but multiplication that overflows returns
``inf`` silently. The hardware records it; one check per batch is enough.

    python examples/flag_monitoring.py
"""

from __future__ import annotations

import fpudirect as fd


def likelihood_ratio(probabilities: list[float], scale: float) -> float:
    ratio = 1.0
    for p in probabilities:
        ratio *= p * scale  # may overflow to inf without any Python error
    return ratio


def main() -> None:
    batches = {
        "clean": ([0.2, 0.5, 0.9, 0.7], 10.0),
        "runaway scale factor": ([0.2, 0.5, 0.9, 0.7], 1e120),
    }
    for name, (probs, scale) in batches.items():
        fd.clear_flags()
        result = likelihood_ratio(probs, scale)
        raised = [f.name for f in fd.Flag if f in fd.flags() & fd.ERRORS]
        verdict = "send for review" if raised else "accept"
        print(f"{name:<22} result={result!r:<10} flags={raised or 'none'!s:<14} -> {verdict}")


if __name__ == "__main__":
    main()
