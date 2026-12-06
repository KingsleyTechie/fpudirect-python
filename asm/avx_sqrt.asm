; SPDX-License-Identifier: MIT
;
; double avx_sqrt(double x)
;
; VEX-encoded twin of sse_sqrt (see avx_add.asm for why both exist).

BITS 64

        vsqrtsd xmm0, xmm0, xmm0
        ret
