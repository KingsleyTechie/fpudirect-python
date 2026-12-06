; SPDX-License-Identifier: MIT
;
; int32_t has_avx(void)
;
; Returns 1 if the processor supports AVX and the operating system saves the
; YMM state (CPUID.1:ECX.OSXSAVE[27] and AVX[28] set, XCR0 bits 1 and 2 set),
; otherwise 0. Used once at load time to choose between the sse_* and avx_*
; routines.

BITS 64

        push    rbx                     ; CPUID clobbers rbx (callee-saved)
        mov     eax, 1
        cpuid
        pop     rbx
        mov     eax, ecx
        and     eax, (1 << 27) | (1 << 28)
        cmp     eax, (1 << 27) | (1 << 28)
        jne     .no
        xor     ecx, ecx
        xgetbv                          ; edx:eax = XCR0
        and     eax, 0x6                ; XMM and YMM state enabled by the OS
        cmp     eax, 0x6
        jne     .no
        mov     eax, 1
        ret
.no:
        xor     eax, eax
        ret
