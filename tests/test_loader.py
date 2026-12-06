# SPDX-License-Identifier: MIT
"""Kernel table integrity and the summation routines."""

from __future__ import annotations

import array
import copy
import json
import math
from fractions import Fraction
from importlib import resources

import pytest

import fpudirect as fd
from fpudirect import _loader


@pytest.fixture(scope="module")
def table() -> dict[str, object]:
    return json.loads(resources.files("fpudirect").joinpath("kernels.json").read_text("utf-8"))


@pytest.mark.portable
def test_every_routine_is_present_and_verified(table: dict[str, object]) -> None:
    assert set(_loader.parse(table)) == set(_loader.SIGNATURES)


@pytest.mark.portable
def test_tampered_code_is_refused(table: dict[str, object]) -> None:
    bad = copy.deepcopy(table)
    k = bad["kernels"]["sse_add"]  # type: ignore[index]
    k["code"] = k["code"].replace("58", "5c")  # ADDSD -> SUBSD
    with pytest.raises(ValueError, match="digest mismatch"):
        _loader.parse(bad)


@pytest.mark.portable
def test_missing_routine_is_reported(table: dict[str, object]) -> None:
    bad = copy.deepcopy(table)
    del bad["kernels"]["x87_sum"]  # type: ignore[attr-defined]
    with pytest.raises(KeyError):
        _loader.parse(bad)


def test_sse_sum_matches_python_left_to_right_sum() -> None:
    values = [math.sin(i) * 1e3 for i in range(10_000)]
    total = 0.0
    for v in values:
        total += v
    assert fd.sse_sum(values) == total


def test_x87_sum_is_far_more_accurate_than_naive_double() -> None:
    values = array.array("d", [0.1] * 1_000_000)
    exact = Fraction(0.1) * len(values)
    err_naive = abs(Fraction(fd.sse_sum(values)) - exact)
    err_x87 = abs(Fraction(fd.x87_sum(values)) - exact)
    assert err_x87 * 500 < err_naive


def test_accepts_numpy_arrays_and_rejects_wrong_dtype() -> None:
    np = pytest.importorskip("numpy")
    assert fd.x87_sum(np.arange(5, dtype=np.float64)) == 10.0
    with pytest.raises(TypeError):
        fd.x87_sum(np.arange(5, dtype=np.float32))


def test_empty_input_and_short_variance() -> None:
    assert fd.x87_sum([]) == 0.0
    with pytest.raises(ValueError):
        fd.x87_variance([1.0])
    assert fd.x87_variance([2, 4, 4, 4, 5, 5, 7, 9]) == pytest.approx(32 / 7, rel=1e-15)


def test_hardware_sine_is_wrong_near_pi() -> None:
    assert abs(fd.x87_sin(math.pi) - math.sin(math.pi)) / math.ulp(math.sin(math.pi)) > 1e9


def test_avx_and_sse_variants_agree_in_every_mode() -> None:
    k = fd._core._k()
    if not k.avx:
        pytest.skip("requires AVX")
    rng = __import__("random").Random(3)
    for op in ("add", "sub", "mul", "div"):
        for mode in fd.RoundingMode:
            with fd.rounding(mode):
                for _ in range(500):
                    a, b = rng.gauss(0, 1e3), rng.gauss(0, 1e-3)
                    assert k["sse_" + op](a, b) == k["avx_" + op](a, b)
