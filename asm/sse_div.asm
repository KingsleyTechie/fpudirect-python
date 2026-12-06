; SPDX-License-Identifier: MIT
;
; double sse_div(double a, double b)
;
; A single DIVSD executed in the rounding mode currently held in MXCSR.
; Because the operation lives behind a native call, an optimising compiler
; (C1/C2, LLVM) cannot fold, hoist or merge it across rounding-mode changes.

BITS 64

        divsd   xmm0, xmm1
        ret
