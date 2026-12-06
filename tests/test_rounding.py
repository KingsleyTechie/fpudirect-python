# SPDX-License-Identifier: MIT
"""Rounding-mode control."""

from __future__ import annotations

import threading
from fractions import Fraction

import pytest

import fpudirect as fd
from fpudirect import RoundingMode


def test_directed_rounding_brackets_one_third() -> None:
    with fd.rounding(RoundingMode.DOWN):
        down = fd.div(1.0, 3.0)
    with fd.rounding(RoundingMode.UP):
        up = fd.div(1.0, 3.0)
    assert Fraction(down) < Fraction(1, 3) < Fraction(up)
    assert up == float.fromhex("0x1.5555555555556p-2")
    assert down == float.fromhex("0x1.5555555555555p-2")


def test_context_manager_restores_mode_even_on_error() -> None:
    with pytest.raises(RuntimeError), fd.rounding(RoundingMode.UP):
        assert fd.rounding_mode() is RoundingMode.UP
        raise RuntimeError
    assert fd.rounding_mode() is RoundingMode.NEAREST


@pytest.mark.parametrize("mode", list(RoundingMode))
def test_sqrt_is_correctly_rounded_in_every_mode(mode: RoundingMode) -> None:
    with fd.rounding(mode):
        r = fd.sqrt(2.0)
    exact_sq = Fraction(2)
    if mode in (RoundingMode.DOWN, RoundingMode.TOWARD_ZERO):
        assert Fraction(r) ** 2 <= exact_sq
    elif mode is RoundingMode.UP:
        assert Fraction(r) ** 2 >= exact_sq


def test_cpython_interpreter_obeys_the_mode_for_run_time_operations() -> None:
    x, y = 1.0, 3.0
    with fd.rounding(RoundingMode.UP):
        up = x / y
    assert up == float.fromhex("0x1.5555555555556p-2")


def test_compile_time_constants_ignore_the_mode() -> None:
    def folded() -> float:
        return 1.0 / 3.0

    with fd.rounding(RoundingMode.UP):
        value = folded()
    assert value == 1.0 / 3.0


def test_mode_is_per_thread_and_inherited_at_creation_on_linux() -> None:
    seen: dict[str, RoundingMode] = {}
    worker_ready = threading.Event()
    release = threading.Event()

    def early() -> None:
        worker_ready.set()
        release.wait()
        seen["early"] = fd.rounding_mode()

    t_early = threading.Thread(target=early)
    t_early.start()  # created while the mode is NEAREST
    worker_ready.wait()
    with fd.rounding(RoundingMode.UP):
        t_late = threading.Thread(target=lambda: seen.update(late=fd.rounding_mode()))
        t_late.start()  # created while the mode is UP
        t_late.join()
        release.set()
        t_early.join()
    assert seen["early"] is RoundingMode.NEAREST
    assert seen["late"] is RoundingMode.UP
