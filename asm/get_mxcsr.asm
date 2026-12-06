; SPDX-License-Identifier: MIT
;
; uint32_t get_mxcsr(void)      STMXCSR: rounding control, masks and sticky flags.

BITS 64

        stmxcsr [rsp - 4]
        mov     eax, [rsp - 4]
        ret
