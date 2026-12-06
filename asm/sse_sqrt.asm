; SPDX-License-Identifier: MIT
;
; double sse_sqrt(double x)
;
; A single SQRTSD in the rounding mode currently held in MXCSR. IEEE 754
; requires the result to be correctly rounded in every mode, which makes it
; safe to use for directed-rounding interval bounds.

BITS 64

        sqrtsd  xmm0, xmm0
        ret
