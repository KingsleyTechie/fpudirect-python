; SPDX-License-Identifier: MIT
;
; double avx_sum(const double *values, int64_t count)
;
; VEX-encoded twin of sse_sum (see avx_add.asm for why both exist).

BITS 64
DEFAULT REL

        vxorpd  xmm0, xmm0, xmm0
        test    rsi, rsi
        jz      .done
.loop:
        vaddsd  xmm0, xmm0, [rdi]
        add     rdi, 8
        dec     rsi
        jnz     .loop
.done:
        ret
