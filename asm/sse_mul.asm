; SPDX-License-Identifier: MIT
;
; double sse_mul(double a, double b)
;
; A single MULSD executed in the rounding mode currently held in MXCSR.
; Because the operation lives behind a native call, an optimising compiler
; (C1/C2, LLVM) cannot fold, hoist or merge it across rounding-mode changes.

BITS 64

        mulsd   xmm0, xmm1
        ret
