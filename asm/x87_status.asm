; SPDX-License-Identifier: MIT
;
; uint32_t x87_status(void)     FNSTSW: x87 status word (exception flags in bits 0..5).

BITS 64

        fnstsw  ax
        movzx   eax, ax
        ret
