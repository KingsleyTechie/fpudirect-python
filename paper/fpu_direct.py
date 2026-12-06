"""fpu_direct.py: direct access to the x86-64 floating point hardware from Python.

The module loads pre-assembled machine code (kernels.json) into a page of
executable memory obtained with mmap, and exposes each routine as a ctypes
function. No C compiler is needed at run time. Linux and x86-64 only.

Routines
  x87_sum(array, n)    sum in 80 bit extended precision on the x87 stack
  x87_var(array, n)    one pass variance with 80 bit accumulators
  x87_fsin(x)          hardware FSIN instruction
  x87_fsqrt(x)         hardware FSQRT instruction
  sse_sum(array, n)    scalar SSE2 sum (53 bit), the baseline compiled code uses
  sse_div(a, b)        one DIVSD instruction
  sse_mul(a, b)        one MULSD instruction
  x87_status()         read the x87 status word (its own exception flags)
  x87_clear()          clear the x87 exception flags
  get_mxcsr()          read the SSE control and status register
  set_mxcsr(v)         write it (rounding mode, exception flags and masks)
  nop_ret(x)           returns x; used to time the call path
"""
import ctypes, json, mmap, os, platform

if platform.machine() not in ("x86_64", "AMD64"):
    raise ImportError("fpu_direct needs an x86-64 processor")

_HERE = os.path.dirname(os.path.abspath(__file__))
_KERNELS = json.load(open(os.path.join(_HERE, "kernels.json")))

_D = ctypes.c_double
_P = ctypes.POINTER(ctypes.c_double)
_L = ctypes.c_long
_U = ctypes.c_uint32
_SIGS = {
    "x87_sum": (_D, _P, _L), "sse_sum": (_D, _P, _L), "x87_var": (_D, _P, _L),
    "x87_fsin": (_D, _D), "x87_fsqrt": (_D, _D), "sse_div": (_D, _D, _D),
    "get_mxcsr": (_U,), "set_mxcsr": (None, _U), "nop_ret": (_D, _D),
    "x87_status": (_U,), "x87_clear": (None,), "sse_mul": (_D, _D, _D),
}

# one executable page holds every routine, 64 byte aligned
_size = sum((len(h) // 2 + 63) // 64 * 64 for h in _KERNELS.values())
_mem = mmap.mmap(-1, max(_size, mmap.PAGESIZE), prot=mmap.PROT_READ | mmap.PROT_WRITE | mmap.PROT_EXEC)
_base = ctypes.addressof(ctypes.c_char.from_buffer(_mem))
_offset = 0
for _name, _hex in _KERNELS.items():
    code = bytes.fromhex(_hex)
    _mem.seek(_offset); _mem.write(code)
    proto = ctypes.CFUNCTYPE(*_SIGS[_name])
    globals()[_name] = proto(_base + _offset)
    _offset += (len(code) + 63) // 64 * 64

# MXCSR layout (Intel SDM vol. 1, 10.2.3)
FLAG_INVALID, FLAG_DENORMAL, FLAG_DIVZERO, FLAG_OVERFLOW, FLAG_UNDERFLOW, FLAG_INEXACT = 1, 2, 4, 8, 16, 32
FLAG_NAMES = {1: "invalid", 2: "denormal", 4: "divide by zero", 8: "overflow", 16: "underflow", 32: "inexact"}
ROUND_NEAREST, ROUND_DOWN, ROUND_UP, ROUND_ZERO = 0, 1, 2, 3


def as_pointer(arr):
    """Pointer to the data of a numpy float64 array (or ctypes array)."""
    if hasattr(arr, "ctypes"):
        return arr.ctypes.data_as(_P)
    return ctypes.cast(arr, _P)


def rounding_mode():
    return (get_mxcsr() >> 13) & 3


class rounding:
    """Context manager that sets the SSE rounding mode and restores it on exit.

    Do not print or format floats inside the block: CPython's float to string
    conversion assumes round to nearest."""
    def __init__(self, mode):
        self.mode = mode
    def __enter__(self):
        self.saved = get_mxcsr()
        set_mxcsr((self.saved & ~(3 << 13)) | (self.mode << 13))
        return self
    def __exit__(self, *exc):
        set_mxcsr(self.saved)


def clear_flags():
    set_mxcsr(get_mxcsr() & ~0x3F)


def raised_flags():
    """Exception flags raised since the last clear_flags(), from MXCSR and the x87 status word."""
    v = get_mxcsr() & 0x3F
    out = [n for b, n in FLAG_NAMES.items() if v & b]
    w = x87_status() & 0x3F
    out += [n + " (x87)" for b, n in FLAG_NAMES.items() if w & b]
    return out


def clear_all_flags():
    clear_flags(); x87_clear()
