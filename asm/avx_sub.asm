; SPDX-License-Identifier: MIT
;
; double avx_sub(double a, double b)
;
; VEX-encoded twin of sse_sub, selected at load time on CPUs with AVX. Calling
; legacy-SSE code while the upper vector state is dirty (as AVX code in NumPy,
; Numba or a JIT leaves it) incurs an SSE/AVX state-transition penalty, measured
; at about 20x the cost of the call on AVX-512 processors.

BITS 64

        vsubsd  xmm0, xmm0, xmm1
        ret
