; SPDX-License-Identifier: MIT
;
; double x87_sum(const double *values, int64_t count)
;
; Sums `count` doubles on the x87 register stack with precision control set to
; extended (64-bit significand). The running total never leaves the 80-bit
; register, so the result is rounded to binary64 exactly once, on return.
;
; ABI     : System V AMD64. rdi = values, rsi = count. Result in xmm0.
; Clobbers: rax, x87 stack (balanced on return). Uses the red zone only.

BITS 64
DEFAULT REL

        fnstcw  [rsp - 16]              ; save caller's x87 control word
        mov     ax, [rsp - 16]
        or      ax, 0x0300              ; PC = 11b: 64-bit significand
        mov     [rsp - 14], ax
        fldcw   [rsp - 14]

        fldz                            ; st0 = 0.0
        test    rsi, rsi
        jz      .done
.loop:
        fadd    qword [rdi]             ; st0 += values[i]   (extended)
        add     rdi, 8
        dec     rsi
        jnz     .loop
.done:
        fstp    qword [rsp - 8]         ; single rounding to binary64
        fldcw   [rsp - 16]              ; restore caller's control word
        movsd   xmm0, [rsp - 8]
        ret
