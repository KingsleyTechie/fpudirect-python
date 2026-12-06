; SPDX-License-Identifier: MIT
;
; void set_mxcsr(uint32_t value)  LDMXCSR. Reserved bits must be zero, or #GP.

BITS 64

        mov     [rsp - 4], edi
        ldmxcsr [rsp - 4]
        ret
