; SPDX-License-Identifier: MIT
;
; double x87_fsin(double x)
;
; Hardware FSIN. WARNING: FSIN reduces its argument with a 66-bit internal
; approximation of pi and is wrong by up to ~1e14 ulp near multiples of pi.
; Exposed for study and legacy reproduction only; do not use for real results.

BITS 64

        movsd   [rsp - 8], xmm0
        fld     qword [rsp - 8]
        fsin
        fstp    qword [rsp - 8]
        movsd   xmm0, [rsp - 8]
        ret
