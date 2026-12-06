; SPDX-License-Identifier: MIT
;
; void x87_clear(void)          FNCLEX: clear the x87 exception flags.

BITS 64

        fnclex
        ret
