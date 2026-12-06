# SPDX-License-Identifier: MIT
from __future__ import annotations

from collections.abc import Iterator

import pytest

import fpudirect as fd


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    if fd.is_supported():
        return
    skip = pytest.mark.skip(reason="fpudirect needs Linux on x86-64")
    for item in items:
        if "portable" not in item.keywords:
            item.add_marker(skip)


@pytest.fixture(autouse=True)
def _clean_fpu_state() -> Iterator[None]:
    """Every test starts and ends in round-to-nearest with no flags raised."""
    if fd.is_supported():
        fd.set_rounding_mode(fd.RoundingMode.NEAREST)
        fd.clear_flags()
    yield
    if fd.is_supported():
        fd.set_rounding_mode(fd.RoundingMode.NEAREST)
