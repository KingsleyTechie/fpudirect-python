# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Clement Barisua Ndeekor and Nnaemeka Kingsley Ugwumba
"""Loads the machine-code routines into executable memory and binds them with ctypes.

Loading follows a write-xor-execute discipline: an anonymous private mapping is
created read-write, the verified routines are copied in, and ``mprotect`` then
makes it read-execute. The memory is never writable and executable at once.
"""

from __future__ import annotations

import ctypes
import ctypes.util
import hashlib
import json
import mmap
import platform
import sys
from collections.abc import Callable
from dataclasses import dataclass
from importlib import resources
from typing import Any

__all__ = ["Kernels", "UnsupportedPlatformError", "load", "parse", "platform_supported"]

_D = ctypes.c_double
_PD = ctypes.POINTER(ctypes.c_double)
_I64 = ctypes.c_int64
_U32 = ctypes.c_uint32
_I32 = ctypes.c_int32

#: ctypes signature (restype, *argtypes) of every routine.
SIGNATURES: dict[str, tuple[Any, ...]] = {
    "x87_sum": (_D, _PD, _I64),
    "x87_var": (_D, _PD, _I64),
    "sse_sum": (_D, _PD, _I64),
    "avx_sum": (_D, _PD, _I64),
    "x87_fsin": (_D, _D),
    "x87_fsqrt": (_D, _D),
    "sse_add": (_D, _D, _D),
    "sse_sub": (_D, _D, _D),
    "sse_mul": (_D, _D, _D),
    "sse_div": (_D, _D, _D),
    "sse_sqrt": (_D, _D),
    "avx_add": (_D, _D, _D),
    "avx_sub": (_D, _D, _D),
    "avx_mul": (_D, _D, _D),
    "avx_div": (_D, _D, _D),
    "avx_sqrt": (_D, _D),
    "get_mxcsr": (_U32,),
    "set_mxcsr": (None, _U32),
    "x87_status": (_U32,),
    "x87_clear": (None,),
    "has_avx": (_I32,),
    "nop_ret": (_D, _D),
}

_ALIGN = 64


class UnsupportedPlatformError(RuntimeError):
    """Raised when the routines cannot run here (they need Linux on x86-64)."""


def platform_supported() -> bool:
    """True on Linux x86-64, the only platform the routines are written for."""
    return sys.platform.startswith("linux") and platform.machine().lower() in ("x86_64", "amd64")


def parse(table: dict[str, Any]) -> dict[str, bytes]:
    """Decodes the kernel table and verifies every SHA-256 digest.

    Raises:
        KeyError: a routine listed in :data:`SIGNATURES` is missing.
        ValueError: a routine's bytes do not match their recorded digest.
    """
    kernels = table["kernels"]
    code: dict[str, bytes] = {}
    for name in SIGNATURES:
        entry = kernels[name]
        raw = bytes.fromhex(entry["code"])
        if hashlib.sha256(raw).hexdigest() != entry["sha256"].lower():
            raise ValueError(f"digest mismatch for routine {name!r}")
        code[name] = raw
    return code


@dataclass(frozen=True)
class Kernels:
    """Bound routines. ``avx`` tells whether the VEX-encoded variants are used."""

    funcs: dict[str, Callable[..., Any]]
    avx: bool
    _mapping: mmap.mmap

    def __getitem__(self, name: str) -> Callable[..., Any]:
        return self.funcs[name]

    def scalar(self, op: str) -> Callable[..., Any]:
        """The ``avx_`` variant of a scalar routine when AVX is available, else ``sse_``."""
        return self.funcs[("avx_" if self.avx else "sse_") + op]


def _libc() -> ctypes.CDLL:
    return ctypes.CDLL(ctypes.util.find_library("c") or "libc.so.6", use_errno=True)


def load() -> Kernels:
    """Maps, verifies and binds all routines. Called once, on first use."""
    if not platform_supported():
        raise UnsupportedPlatformError(
            f"fpudirect requires Linux on x86-64; found {sys.platform} on {platform.machine()}"
        )
    table = json.loads(resources.files(__package__).joinpath("kernels.json").read_text("utf-8"))
    code = parse(table)

    size = sum((len(b) + _ALIGN - 1) // _ALIGN * _ALIGN for b in code.values())
    size = (size + mmap.PAGESIZE - 1) // mmap.PAGESIZE * mmap.PAGESIZE
    mapping = mmap.mmap(-1, size, prot=mmap.PROT_READ | mmap.PROT_WRITE)

    offsets: dict[str, int] = {}
    offset = 0
    for name, raw in code.items():
        mapping.seek(offset)
        mapping.write(raw)
        offsets[name] = offset
        offset += (len(raw) + _ALIGN - 1) // _ALIGN * _ALIGN

    base = ctypes.addressof(ctypes.c_char.from_buffer(mapping))
    libc = _libc()
    libc.mprotect.argtypes = (ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int)
    libc.mprotect.restype = ctypes.c_int
    if libc.mprotect(base, size, mmap.PROT_READ | mmap.PROT_EXEC) != 0:
        err = ctypes.get_errno()
        raise UnsupportedPlatformError(f"mprotect(PROT_READ|PROT_EXEC) failed, errno {err}")

    funcs: dict[str, Callable[..., Any]] = {}
    for name, off in offsets.items():
        restype, *argtypes = SIGNATURES[name]
        funcs[name] = ctypes.CFUNCTYPE(restype, *argtypes)(base + off)

    return Kernels(funcs=funcs, avx=bool(funcs["has_avx"]()), _mapping=mapping)
