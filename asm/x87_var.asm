; SPDX-License-Identifier: MIT
;
; double x87_var(const double *values, int64_t count)
;
; Textbook one-pass sample variance  (sum(x^2) - sum(x)^2 / n) / (n - 1)
; with both accumulators held in 80-bit x87 registers. Provided to reproduce
; legacy extended-precision behaviour; prefer a two-pass or Welford algorithm
; for new code (see docs/results.md).
;
; ABI     : System V AMD64. rdi = values, rsi = count (must be >= 2).
; Clobbers: rax, rcx, x87 stack (balanced on return). Red zone only.

BITS 64
DEFAULT REL

        fnstcw  [rsp - 16]
        mov     ax, [rsp - 16]
        or      ax, 0x0300              ; extended precision
        mov     [rsp - 14], ax
        fldcw   [rsp - 14]
        mov     [rsp - 24], rsi         ; n as int64 for FILD

        fldz                            ; sumsq
        fldz                            ; sum            | st0=sum st1=sumsq
        mov     rcx, rsi
.loop:
        fld     qword [rdi]             ; x sum sumsq
        fld     st0                     ; x x sum sumsq
        fmul    st0, st0                ; x2 x sum sumsq
        faddp   st3, st0                ; x sum sumsq+x2
        faddp   st1, st0                ; sum+x sumsq
        add     rdi, 8
        dec     rcx
        jnz     .loop

        fld     st0                     ; sum sum sumsq
        fmul    st0, st0                ; sum2 sum sumsq
        fild    qword [rsp - 24]        ; n sum2 sum sumsq
        fdivp   st1, st0                ; sum2/n sum sumsq
        fsubp   st2, st0                ; sum ss
        fstp    st0                     ; ss
        fild    qword [rsp - 24]        ; n ss
        fld1                            ; 1 n ss
        fsubp   st1, st0                ; n-1 ss
        fdivp   st1, st0                ; ss/(n-1)

        fstp    qword [rsp - 8]
        fldcw   [rsp - 16]
        movsd   xmm0, [rsp - 8]
        ret
