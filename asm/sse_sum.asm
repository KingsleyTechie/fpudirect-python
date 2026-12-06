; SPDX-License-Identifier: MIT
;
; double sse_sum(const double *values, int64_t count)
;
; Naive left-to-right binary64 summation with scalar SSE2 (ADDSD). This is the
; code a JIT or C compiler emits for a plain `for` loop; it is included as the
; reference against which x87_sum is measured.

BITS 64
DEFAULT REL

        pxor    xmm0, xmm0
        test    rsi, rsi
        jz      .done
.loop:
        addsd   xmm0, [rdi]
        add     rdi, 8
        dec     rsi
        jnz     .loop
.done:
        ret
