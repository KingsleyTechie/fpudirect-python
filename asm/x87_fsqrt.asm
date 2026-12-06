; SPDX-License-Identifier: MIT
;
; double x87_fsqrt(double x)
;
; Hardware FSQRT in extended precision, then stored as binary64. The second
; rounding makes ~2.4e-4 of results differ from the correctly rounded SQRTSD.

BITS 64

        movsd   [rsp - 8], xmm0
        fld     qword [rsp - 8]
        fsqrt
        fstp    qword [rsp - 8]
        movsd   xmm0, [rsp - 8]
        ret
