	.section	__TEXT,__text,regular,pure_instructions
	.build_version macos, 15, 0	sdk_version 15, 5
	.globl	_decode_rows                    ; -- Begin function decode_rows
	.p2align	2
_decode_rows:                           ; @decode_rows
	.cfi_startproc
; %bb.0:
	stp	x28, x27, [sp, #-96]!           ; 16-byte Folded Spill
	stp	x26, x25, [sp, #16]             ; 16-byte Folded Spill
	stp	x24, x23, [sp, #32]             ; 16-byte Folded Spill
	stp	x22, x21, [sp, #48]             ; 16-byte Folded Spill
	stp	x20, x19, [sp, #64]             ; 16-byte Folded Spill
	stp	x29, x30, [sp, #80]             ; 16-byte Folded Spill
	add	x29, sp, #80
	sub	sp, sp, #544
	.cfi_def_cfa w29, 16
	.cfi_offset w30, -8
	.cfi_offset w29, -16
	.cfi_offset w19, -24
	.cfi_offset w20, -32
	.cfi_offset w21, -40
	.cfi_offset w22, -48
	.cfi_offset w23, -56
	.cfi_offset w24, -64
	.cfi_offset w25, -72
	.cfi_offset w26, -80
	.cfi_offset w27, -88
	.cfi_offset w28, -96
                                        ; kill: def $d1 killed $d1 def $q1
	str	x1, [sp, #8]                    ; 8-byte Folded Spill
	str	x0, [sp, #248]                  ; 8-byte Folded Spill
Lloh0:
	adrp	x8, ___stack_chk_guard@GOTPAGE
Lloh1:
	ldr	x8, [x8, ___stack_chk_guard@GOTPAGEOFF]
Lloh2:
	ldr	x8, [x8]
	stur	x8, [x29, #-96]
	cbz	x4, LBB0_41
; %bb.1:
	mov	x20, x4
	mov	x21, x3
	cbz	x3, LBB0_35
; %bb.2:
	mov	x22, x2
	cbz	x2, LBB0_37
; %bb.3:
	fmov	d3, d0
	mov	x24, #0                         ; =0x0
	lsl	x9, x22, #3
	mul	x10, x21, x22
	add	x8, x22, x22, lsl #1
	lsl	x8, x8, #2
	stp	x8, x9, [sp, #144]              ; 16-byte Folded Spill
	mov	w8, #12                         ; =0xc
	dup.2d	v0, v1[0]
	str	q0, [sp, #128]                  ; 16-byte Folded Spill
	lsl	x11, x10, #3
	add	x9, x10, x10, lsl #1
	lsl	x9, x9, #2
	stp	x9, x11, [sp, #112]             ; 16-byte Folded Spill
	add	x9, sp, #272
	add	x9, x9, #32
	str	x9, [sp, #104]                  ; 8-byte Folded Spill
	ldr	x9, [sp, #8]                    ; 8-byte Folded Reload
	add	x23, x9, #12
	add	x25, x23, x22, lsl #2
	lsl	x13, x10, #4
	str	x13, [sp]                       ; 8-byte Folded Spill
	lsl	x13, x22, #4
	str	x13, [sp, #48]                  ; 8-byte Folded Spill
	str	x10, [sp, #184]                 ; 8-byte Folded Spill
	lsl	x28, x10, #2
	madd	x10, x22, x8, x9
	add	x8, x9, x22, lsl #3
	add	x27, x8, #8
	str	q1, [sp, #160]                  ; 16-byte Folded Spill
	str	q3, [sp, #224]                  ; 16-byte Folded Spill
	b	LBB0_5
LBB0_4:                                 ;   in Loop: Header=BB0_5 Depth=1
	add	x24, x24, #4
	ldp	x25, x23, [sp, #32]             ; 16-byte Folded Reload
	ldr	x8, [sp]                        ; 8-byte Folded Reload
	add	x25, x25, x8
	add	x23, x23, x8
	ldp	x27, x10, [sp, #16]             ; 16-byte Folded Reload
	add	x10, x10, x8
	add	x27, x27, x8
	cmp	x24, x20
	b.hs	LBB0_41
LBB0_5:                                 ; =>This Loop Header: Depth=1
                                        ;     Child Loop BB0_7 Depth 2
                                        ;       Child Loop BB0_10 Depth 3
                                        ;         Child Loop BB0_14 Depth 4
	mov	x14, #0                         ; =0x0
	ldr	x8, [sp, #184]                  ; 8-byte Folded Reload
	mul	x8, x24, x8
	ldr	x9, [sp, #8]                    ; 8-byte Folded Reload
	add	x8, x9, x8, lsl #2
	str	x8, [sp, #56]                   ; 8-byte Folded Spill
	sub	x8, x20, x24
	str	x8, [sp, #256]                  ; 8-byte Folded Spill
	stp	x27, x10, [sp, #16]             ; 16-byte Folded Spill
	stp	x25, x23, [sp, #32]             ; 16-byte Folded Spill
	b	LBB0_7
LBB0_6:                                 ;   in Loop: Header=BB0_7 Depth=2
	ldp	x27, x14, [sp, #88]             ; 16-byte Folded Reload
	add	x14, x14, #4
	ldr	x8, [sp, #48]                   ; 8-byte Folded Reload
	ldp	x25, x23, [sp, #64]             ; 16-byte Folded Reload
	add	x25, x25, x8
	add	x23, x23, x8
	ldr	x10, [sp, #80]                  ; 8-byte Folded Reload
	add	x10, x10, x8
	add	x27, x27, x8
	cmp	x14, x21
	b.hs	LBB0_4
LBB0_7:                                 ;   Parent Loop BB0_5 Depth=1
                                        ; =>  This Loop Header: Depth=2
                                        ;       Child Loop BB0_10 Depth 3
                                        ;         Child Loop BB0_14 Depth 4
	mov	x26, #0                         ; =0x0
	mul	x8, x14, x22
	ldr	x9, [sp, #56]                   ; 8-byte Folded Reload
	add	x11, x9, x8, lsl #2
	sub	x8, x21, x14
	stp	x11, x8, [sp, #208]             ; 16-byte Folded Spill
	orr	x19, x14, #0x1
	orr	x15, x14, #0x2
	stp	x27, x14, [sp, #88]             ; 16-byte Folded Spill
	orr	x16, x14, #0x3
	stp	x23, x10, [sp, #72]             ; 16-byte Folded Spill
	mov	x17, x10
	str	x25, [sp, #64]                  ; 8-byte Folded Spill
	stp	x16, x15, [sp, #192]            ; 16-byte Folded Spill
	b	LBB0_10
LBB0_8:                                 ;   in Loop: Header=BB0_10 Depth=3
	ldp	q0, q1, [sp, #272]
	fcvtl2	v2.2d, v0.4s
	fcvtl	v0.2d, v0.2s
	ldr	q3, [sp, #224]                  ; 16-byte Folded Reload
	fmul.2d	v0, v0, v3[0]
	ldr	x8, [sp, #208]                  ; 8-byte Folded Reload
	add	x9, x8, x26, lsl #2
	fmul.2d	v2, v2, v3[0]
	ldr	q4, [sp, #128]                  ; 16-byte Folded Reload
	fadd.2d	v2, v2, v4
	fadd.2d	v0, v0, v4
	fcvtn	v0.2s, v0.2d
	fcvtn2	v0.4s, v2.2d
	str	q0, [x9]
	lsl	x8, x22, #2
	fcvtl2	v0.2d, v1.4s
	fcvtl	v1.2d, v1.2s
	fmul.2d	v1, v1, v3[0]
	fmul.2d	v0, v0, v3[0]
	fadd.2d	v0, v0, v4
	fadd.2d	v1, v1, v4
	fcvtn	v1.2s, v1.2d
	fcvtn2	v1.4s, v0.2d
	str	q1, [x9, x8]
	ldp	q0, q1, [sp, #304]
	fcvtl2	v2.2d, v0.4s
	fcvtl	v0.2d, v0.2s
	fmul.2d	v0, v0, v3[0]
	fmul.2d	v2, v2, v3[0]
	fadd.2d	v2, v2, v4
	fadd.2d	v0, v0, v4
	fcvtn	v0.2s, v0.2d
	fcvtn2	v0.4s, v2.2d
	ldp	x12, x11, [sp, #144]            ; 16-byte Folded Reload
	str	q0, [x9, x11]
	fcvtl2	v0.2d, v1.4s
	fcvtl	v1.2d, v1.2s
	fmul.2d	v1, v1, v3[0]
	fmul.2d	v0, v0, v3[0]
	fadd.2d	v0, v0, v4
	fadd.2d	v1, v1, v4
	fcvtn	v1.2s, v1.2d
	fcvtn2	v1.4s, v0.2d
	str	q1, [x9, x12]
	ldr	x10, [sp, #184]                 ; 8-byte Folded Reload
	add	x10, x9, x10, lsl #2
	ldp	q0, q1, [sp, #336]
	fcvtl2	v2.2d, v0.4s
	fcvtl	v0.2d, v0.2s
	fmul.2d	v0, v0, v3[0]
	fmul.2d	v2, v2, v3[0]
	fadd.2d	v2, v2, v4
	fadd.2d	v0, v0, v4
	fcvtn	v0.2s, v0.2d
	fcvtn2	v0.4s, v2.2d
	str	q0, [x10]
	fcvtl2	v0.2d, v1.4s
	fcvtl	v1.2d, v1.2s
	fmul.2d	v1, v1, v3[0]
	fmul.2d	v0, v0, v3[0]
	fadd.2d	v0, v0, v4
	fadd.2d	v1, v1, v4
	fcvtn	v1.2s, v1.2d
	fcvtn2	v1.4s, v0.2d
	str	q1, [x10, x8]
	ldp	q0, q1, [sp, #368]
	fcvtl2	v2.2d, v0.4s
	fcvtl	v0.2d, v0.2s
	fmul.2d	v0, v0, v3[0]
	fmul.2d	v2, v2, v3[0]
	fadd.2d	v2, v2, v4
	fadd.2d	v0, v0, v4
	fcvtn	v0.2s, v0.2d
	fcvtn2	v0.4s, v2.2d
	str	q0, [x10, x11]
	fcvtl2	v0.2d, v1.4s
	fcvtl	v1.2d, v1.2s
	fmul.2d	v1, v1, v3[0]
	fmul.2d	v0, v0, v3[0]
	fadd.2d	v0, v0, v4
	fadd.2d	v1, v1, v4
	fcvtn	v1.2s, v1.2d
	fcvtn2	v1.4s, v0.2d
	str	q1, [x10, x12]
	ldr	x10, [sp, #120]                 ; 8-byte Folded Reload
	add	x10, x9, x10
	ldp	q0, q1, [sp, #400]
	fcvtl2	v2.2d, v0.4s
	fcvtl	v0.2d, v0.2s
	fmul.2d	v0, v0, v3[0]
	fmul.2d	v2, v2, v3[0]
	fadd.2d	v2, v2, v4
	fadd.2d	v0, v0, v4
	fcvtn	v0.2s, v0.2d
	fcvtn2	v0.4s, v2.2d
	str	q0, [x10]
	fcvtl2	v0.2d, v1.4s
	fcvtl	v1.2d, v1.2s
	fmul.2d	v1, v1, v3[0]
	fmul.2d	v0, v0, v3[0]
	fadd.2d	v0, v0, v4
	fadd.2d	v1, v1, v4
	fcvtn	v1.2s, v1.2d
	fcvtn2	v1.4s, v0.2d
	str	q1, [x10, x8]
	ldp	q0, q1, [sp, #432]
	fcvtl2	v2.2d, v0.4s
	fcvtl	v0.2d, v0.2s
	fmul.2d	v0, v0, v3[0]
	fmul.2d	v2, v2, v3[0]
	fadd.2d	v2, v2, v4
	fadd.2d	v0, v0, v4
	fcvtn	v0.2s, v0.2d
	fcvtn2	v0.4s, v2.2d
	str	q0, [x10, x11]
	fcvtl2	v0.2d, v1.4s
	fcvtl	v1.2d, v1.2s
	fmul.2d	v1, v1, v3[0]
	fmul.2d	v0, v0, v3[0]
	fadd.2d	v0, v0, v4
	fadd.2d	v1, v1, v4
	fcvtn	v1.2s, v1.2d
	fcvtn2	v1.4s, v0.2d
	str	q1, [x10, x12]
	ldr	x10, [sp, #112]                 ; 8-byte Folded Reload
	add	x9, x9, x10
	ldp	q0, q1, [sp, #464]
	fcvtl2	v2.2d, v0.4s
	fcvtl	v0.2d, v0.2s
	fmul.2d	v0, v0, v3[0]
	fmul.2d	v2, v2, v3[0]
	fadd.2d	v2, v2, v4
	fadd.2d	v0, v0, v4
	fcvtn	v0.2s, v0.2d
	fcvtn2	v0.4s, v2.2d
	str	q0, [x9]
	fcvtl2	v0.2d, v1.4s
	fcvtl	v1.2d, v1.2s
	fmul.2d	v1, v1, v3[0]
	fmul.2d	v0, v0, v3[0]
	fadd.2d	v0, v0, v4
	fadd.2d	v1, v1, v4
	fcvtn	v1.2s, v1.2d
	fcvtn2	v1.4s, v0.2d
	str	q1, [x9, x8]
	ldp	q0, q1, [sp, #496]
	fcvtl2	v2.2d, v0.4s
	fcvtl	v0.2d, v0.2s
	fmul.2d	v0, v0, v3[0]
	fmul.2d	v2, v2, v3[0]
	fadd.2d	v2, v2, v4
	fadd.2d	v0, v0, v4
	fcvtn	v0.2s, v0.2d
	fcvtn2	v0.4s, v2.2d
	str	q0, [x9, x11]
	fcvtl2	v0.2d, v1.4s
	fcvtl	v1.2d, v1.2s
	fmul.2d	v1, v1, v3[0]
	fmul.2d	v0, v0, v3[0]
	fadd.2d	v0, v0, v4
	fadd.2d	v1, v1, v4
	fcvtn	v1.2s, v1.2d
	fcvtn2	v1.4s, v0.2d
	str	q1, [x9, x12]
	ldr	x17, [sp, #264]                 ; 8-byte Folded Reload
LBB0_9:                                 ;   in Loop: Header=BB0_10 Depth=3
	add	x26, x26, #4
	add	x25, x25, #16
	add	x23, x23, #16
	add	x17, x17, #16
	add	x27, x27, #16
	cmp	x26, x22
	b.hs	LBB0_6
LBB0_10:                                ;   Parent Loop BB0_5 Depth=1
                                        ;     Parent Loop BB0_7 Depth=2
                                        ; =>    This Loop Header: Depth=3
                                        ;         Child Loop BB0_14 Depth 4
	str	x17, [sp, #264]                 ; 8-byte Folded Spill
	add	x1, sp, #272
	ldr	x0, [sp, #248]                  ; 8-byte Folded Reload
	bl	_zfp_decode_block_float_3
	ldr	x8, [sp, #256]                  ; 8-byte Folded Reload
	cmp	x8, #4
	b.lo	LBB0_13
; %bb.11:                               ;   in Loop: Header=BB0_10 Depth=3
	ldr	x8, [sp, #216]                  ; 8-byte Folded Reload
	cmp	x8, #4
	b.lo	LBB0_13
; %bb.12:                               ;   in Loop: Header=BB0_10 Depth=3
	sub	x8, x22, x26
	cmp	x8, #3
	b.hi	LBB0_8
LBB0_13:                                ;   in Loop: Header=BB0_10 Depth=3
	mov	x8, #0                          ; =0x0
	mov	x9, #0                          ; =0x0
	orr	x10, x26, #0x1
	orr	x11, x26, #0x2
	orr	x12, x26, #0x3
	ldr	x13, [sp, #104]                 ; 8-byte Folded Reload
	ldr	q1, [sp, #160]                  ; 16-byte Folded Reload
	ldr	q3, [sp, #224]                  ; 16-byte Folded Reload
	ldp	x16, x15, [sp, #192]            ; 16-byte Folded Reload
	ldr	x17, [sp, #264]                 ; 8-byte Folded Reload
LBB0_14:                                ;   Parent Loop BB0_5 Depth=1
                                        ;     Parent Loop BB0_7 Depth=2
                                        ;       Parent Loop BB0_10 Depth=3
                                        ; =>      This Inner Loop Header: Depth=4
	add	x14, x23, x8
	ldur	s0, [x13, #-32]
	fcvt	d0, s0
	fmul	d0, d0, d3
	fadd	d0, d0, d1
	fcvt	s0, d0
	stur	s0, [x14, #-12]
	cmp	x10, x22
	b.hs	LBB0_18
; %bb.15:                               ;   in Loop: Header=BB0_14 Depth=4
	ldur	s0, [x13, #-28]
	fcvt	d0, s0
	fmul	d0, d0, d3
	fadd	d0, d0, d1
	fcvt	s0, d0
	stur	s0, [x14, #-8]
	cmp	x11, x22
	b.hs	LBB0_18
; %bb.16:                               ;   in Loop: Header=BB0_14 Depth=4
	ldur	s0, [x13, #-24]
	fcvt	d0, s0
	fmul	d0, d0, d3
	fadd	d0, d0, d1
	fcvt	s0, d0
	add	x14, x23, x8
	stur	s0, [x14, #-4]
	cmp	x12, x22
	b.hs	LBB0_18
; %bb.17:                               ;   in Loop: Header=BB0_14 Depth=4
	ldur	s0, [x13, #-20]
	fcvt	d0, s0
	fmul	d0, d0, d3
	fadd	d0, d0, d1
	fcvt	s0, d0
	str	s0, [x23, x8]
LBB0_18:                                ;   in Loop: Header=BB0_14 Depth=4
	cmp	x19, x21
	b.hs	LBB0_33
; %bb.19:                               ;   in Loop: Header=BB0_14 Depth=4
	add	x14, x25, x8
	ldur	s0, [x13, #-16]
	fcvt	d0, s0
	fmul	d0, d0, d3
	fadd	d0, d0, d1
	fcvt	s0, d0
	stur	s0, [x14, #-12]
	cmp	x10, x22
	b.hs	LBB0_23
; %bb.20:                               ;   in Loop: Header=BB0_14 Depth=4
	ldur	s0, [x13, #-12]
	fcvt	d0, s0
	fmul	d0, d0, d3
	fadd	d0, d0, d1
	fcvt	s0, d0
	stur	s0, [x14, #-8]
	cmp	x11, x22
	b.hs	LBB0_23
; %bb.21:                               ;   in Loop: Header=BB0_14 Depth=4
	ldur	s0, [x13, #-8]
	fcvt	d0, s0
	fmul	d0, d0, d3
	fadd	d0, d0, d1
	fcvt	s0, d0
	add	x14, x25, x8
	stur	s0, [x14, #-4]
	cmp	x12, x22
	b.hs	LBB0_23
; %bb.22:                               ;   in Loop: Header=BB0_14 Depth=4
	ldur	s0, [x13, #-4]
	fcvt	d0, s0
	fmul	d0, d0, d3
	fadd	d0, d0, d1
	fcvt	s0, d0
	str	s0, [x25, x8]
LBB0_23:                                ;   in Loop: Header=BB0_14 Depth=4
	cmp	x15, x21
	b.hs	LBB0_33
; %bb.24:                               ;   in Loop: Header=BB0_14 Depth=4
	add	x14, x27, x8
	ldr	s0, [x13]
	fcvt	d0, s0
	fmul	d0, d0, d3
	fadd	d0, d0, d1
	fcvt	s0, d0
	stur	s0, [x14, #-8]
	cmp	x10, x22
	b.hs	LBB0_28
; %bb.25:                               ;   in Loop: Header=BB0_14 Depth=4
	ldr	s0, [x13, #4]
	fcvt	d0, s0
	fmul	d0, d0, d3
	fadd	d0, d0, d1
	fcvt	s0, d0
	stur	s0, [x14, #-4]
	cmp	x11, x22
	b.hs	LBB0_28
; %bb.26:                               ;   in Loop: Header=BB0_14 Depth=4
	ldr	s0, [x13, #8]
	fcvt	d0, s0
	fmul	d0, d0, d3
	fadd	d0, d0, d1
	fcvt	s0, d0
	str	s0, [x27, x8]
	cmp	x12, x22
	b.hs	LBB0_28
; %bb.27:                               ;   in Loop: Header=BB0_14 Depth=4
	ldr	s0, [x13, #12]
	fcvt	d0, s0
	fmul	d0, d0, d3
	fadd	d0, d0, d1
	fcvt	s0, d0
	add	x14, x27, x8
	str	s0, [x14, #4]
LBB0_28:                                ;   in Loop: Header=BB0_14 Depth=4
	cmp	x16, x21
	b.hs	LBB0_33
; %bb.29:                               ;   in Loop: Header=BB0_14 Depth=4
	ldr	s0, [x13, #16]
	fcvt	d0, s0
	fmul	d0, d0, d3
	fadd	d0, d0, d1
	fcvt	s0, d0
	str	s0, [x17, x8]
	cmp	x10, x22
	b.hs	LBB0_33
; %bb.30:                               ;   in Loop: Header=BB0_14 Depth=4
	ldr	s0, [x13, #20]
	fcvt	d0, s0
	fmul	d0, d0, d3
	fadd	d0, d0, d1
	fcvt	s0, d0
	add	x14, x17, x8
	str	s0, [x14, #4]
	cmp	x11, x22
	b.hs	LBB0_33
; %bb.31:                               ;   in Loop: Header=BB0_14 Depth=4
	ldr	s0, [x13, #24]
	fcvt	d0, s0
	fmul	d0, d0, d3
	fadd	d0, d0, d1
	fcvt	s0, d0
	str	s0, [x14, #8]
	cmp	x12, x22
	b.hs	LBB0_33
; %bb.32:                               ;   in Loop: Header=BB0_14 Depth=4
	ldr	s0, [x13, #28]
	fcvt	d0, s0
	fmul	d0, d0, d3
	fadd	d0, d0, d1
	fcvt	s0, d0
	add	x14, x17, x8
	str	s0, [x14, #12]
LBB0_33:                                ;   in Loop: Header=BB0_14 Depth=4
	cmp	x9, #2
	b.hi	LBB0_9
; %bb.34:                               ;   in Loop: Header=BB0_14 Depth=4
	add	x9, x9, #1
	add	x13, x13, #64
	add	x8, x8, x28
	add	x14, x9, x24
	cmp	x14, x20
	b.lo	LBB0_14
	b	LBB0_9
LBB0_35:
	mov	x8, #0                          ; =0x0
LBB0_36:                                ; =>This Inner Loop Header: Depth=1
	add	x8, x8, #4
	cmp	x8, x20
	b.lo	LBB0_36
	b	LBB0_41
LBB0_37:
	mov	x8, #0                          ; =0x0
LBB0_38:                                ; =>This Loop Header: Depth=1
                                        ;     Child Loop BB0_39 Depth 2
	mov	x9, #0                          ; =0x0
LBB0_39:                                ;   Parent Loop BB0_38 Depth=1
                                        ; =>  This Inner Loop Header: Depth=2
	add	x9, x9, #4
	cmp	x9, x21
	b.lo	LBB0_39
; %bb.40:                               ;   in Loop: Header=BB0_38 Depth=1
	add	x8, x8, #4
	cmp	x8, x20
	b.lo	LBB0_38
LBB0_41:
	ldr	x19, [sp, #248]                 ; 8-byte Folded Reload
	mov	x0, x19
	bl	_zfp_stream_bit_stream
	bl	_stream_align
	mov	x0, x19
	bl	_zfp_stream_bit_stream
	bl	_stream_size
	ldur	x8, [x29, #-96]
Lloh3:
	adrp	x9, ___stack_chk_guard@GOTPAGE
Lloh4:
	ldr	x9, [x9, ___stack_chk_guard@GOTPAGEOFF]
Lloh5:
	ldr	x9, [x9]
	cmp	x9, x8
	b.ne	LBB0_43
; %bb.42:
	add	sp, sp, #544
	ldp	x29, x30, [sp, #80]             ; 16-byte Folded Reload
	ldp	x20, x19, [sp, #64]             ; 16-byte Folded Reload
	ldp	x22, x21, [sp, #48]             ; 16-byte Folded Reload
	ldp	x24, x23, [sp, #32]             ; 16-byte Folded Reload
	ldp	x26, x25, [sp, #16]             ; 16-byte Folded Reload
	ldp	x28, x27, [sp], #96             ; 16-byte Folded Reload
	ret
LBB0_43:
	bl	___stack_chk_fail
	.loh AdrpLdrGotLdr	Lloh0, Lloh1, Lloh2
	.loh AdrpLdrGotLdr	Lloh3, Lloh4, Lloh5
	.cfi_endproc
                                        ; -- End function
	.globl	_decode_neon                    ; -- Begin function decode_neon
	.p2align	2
_decode_neon:                           ; @decode_neon
	.cfi_startproc
; %bb.0:
	stp	x28, x27, [sp, #-96]!           ; 16-byte Folded Spill
	stp	x26, x25, [sp, #16]             ; 16-byte Folded Spill
	stp	x24, x23, [sp, #32]             ; 16-byte Folded Spill
	stp	x22, x21, [sp, #48]             ; 16-byte Folded Spill
	stp	x20, x19, [sp, #64]             ; 16-byte Folded Spill
	stp	x29, x30, [sp, #80]             ; 16-byte Folded Spill
	add	x29, sp, #80
	sub	sp, sp, #544
	.cfi_def_cfa w29, 16
	.cfi_offset w30, -8
	.cfi_offset w29, -16
	.cfi_offset w19, -24
	.cfi_offset w20, -32
	.cfi_offset w21, -40
	.cfi_offset w22, -48
	.cfi_offset w23, -56
	.cfi_offset w24, -64
	.cfi_offset w25, -72
	.cfi_offset w26, -80
	.cfi_offset w27, -88
	.cfi_offset w28, -96
                                        ; kill: def $d1 killed $d1 def $q1
	str	x1, [sp, #8]                    ; 8-byte Folded Spill
	str	x0, [sp, #248]                  ; 8-byte Folded Spill
Lloh6:
	adrp	x8, ___stack_chk_guard@GOTPAGE
Lloh7:
	ldr	x8, [x8, ___stack_chk_guard@GOTPAGEOFF]
Lloh8:
	ldr	x8, [x8]
	stur	x8, [x29, #-96]
	cbz	x4, LBB1_41
; %bb.1:
	mov	x20, x4
	mov	x21, x3
	cbz	x3, LBB1_35
; %bb.2:
	mov	x22, x2
	cbz	x2, LBB1_37
; %bb.3:
	fmov	d3, d0
	mov	x24, #0                         ; =0x0
	mul	x12, x21, x22
	lsl	x8, x22, #1
	add	x9, x8, x22
	lsl	x11, x12, #3
	add	x10, x12, x12, lsl #1
	lsl	x10, x10, #2
	stp	x10, x11, [sp, #144]            ; 16-byte Folded Spill
	mov	w10, #12                        ; =0xc
	dup.2d	v0, v1[0]
	str	q0, [sp, #128]                  ; 16-byte Folded Spill
	add	x11, sp, #272
	add	x11, x11, #32
	str	x11, [sp, #120]                 ; 8-byte Folded Spill
	ldr	x11, [sp, #8]                   ; 8-byte Folded Reload
	add	x27, x11, #12
	add	x25, x27, x22, lsl #2
	lsl	x15, x12, #4
	str	x15, [sp]                       ; 8-byte Folded Spill
	lsl	x15, x22, #4
	str	x15, [sp, #48]                  ; 8-byte Folded Spill
	str	x12, [sp, #184]                 ; 8-byte Folded Spill
	lsl	x23, x12, #2
	madd	x12, x22, x10, x11
	add	x10, x11, x22, lsl #3
	add	x26, x10, #8
	lsl	x10, x8, #2
	lsl	x8, x9, #2
	stp	x8, x10, [sp, #104]             ; 16-byte Folded Spill
	str	q1, [sp, #160]                  ; 16-byte Folded Spill
	str	q3, [sp, #224]                  ; 16-byte Folded Spill
	b	LBB1_5
LBB1_4:                                 ;   in Loop: Header=BB1_5 Depth=1
	add	x24, x24, #4
	ldp	x25, x27, [sp, #32]             ; 16-byte Folded Reload
	ldr	x8, [sp]                        ; 8-byte Folded Reload
	add	x25, x25, x8
	add	x27, x27, x8
	ldp	x26, x12, [sp, #16]             ; 16-byte Folded Reload
	add	x12, x12, x8
	add	x26, x26, x8
	cmp	x24, x20
	b.hs	LBB1_41
LBB1_5:                                 ; =>This Loop Header: Depth=1
                                        ;     Child Loop BB1_7 Depth 2
                                        ;       Child Loop BB1_10 Depth 3
                                        ;         Child Loop BB1_14 Depth 4
	mov	x11, #0                         ; =0x0
	ldr	x8, [sp, #184]                  ; 8-byte Folded Reload
	mul	x8, x24, x8
	ldr	x9, [sp, #8]                    ; 8-byte Folded Reload
	add	x8, x9, x8, lsl #2
	str	x8, [sp, #56]                   ; 8-byte Folded Spill
	sub	x8, x20, x24
	str	x8, [sp, #256]                  ; 8-byte Folded Spill
	stp	x26, x12, [sp, #16]             ; 16-byte Folded Spill
	stp	x25, x27, [sp, #32]             ; 16-byte Folded Spill
	b	LBB1_7
LBB1_6:                                 ;   in Loop: Header=BB1_7 Depth=2
	ldp	x26, x11, [sp, #88]             ; 16-byte Folded Reload
	add	x11, x11, #4
	ldr	x8, [sp, #48]                   ; 8-byte Folded Reload
	ldp	x25, x27, [sp, #64]             ; 16-byte Folded Reload
	add	x25, x25, x8
	add	x27, x27, x8
	ldr	x12, [sp, #80]                  ; 8-byte Folded Reload
	add	x12, x12, x8
	add	x26, x26, x8
	cmp	x11, x21
	b.hs	LBB1_4
LBB1_7:                                 ;   Parent Loop BB1_5 Depth=1
                                        ; =>  This Loop Header: Depth=2
                                        ;       Child Loop BB1_10 Depth 3
                                        ;         Child Loop BB1_14 Depth 4
	mov	x28, #0                         ; =0x0
	mul	x8, x11, x22
	ldr	x9, [sp, #56]                   ; 8-byte Folded Reload
	add	x10, x9, x8, lsl #2
	sub	x8, x21, x11
	stp	x10, x8, [sp, #208]             ; 16-byte Folded Spill
	orr	x19, x11, #0x1
	orr	x15, x11, #0x2
	stp	x26, x11, [sp, #88]             ; 16-byte Folded Spill
	orr	x16, x11, #0x3
	stp	x27, x12, [sp, #72]             ; 16-byte Folded Spill
	mov	x17, x12
	str	x25, [sp, #64]                  ; 8-byte Folded Spill
	stp	x16, x15, [sp, #192]            ; 16-byte Folded Spill
	b	LBB1_10
LBB1_8:                                 ;   in Loop: Header=BB1_10 Depth=3
	ldp	q0, q1, [sp, #272]
	fcvtl	v2.2d, v0.2s
	fcvtl2	v0.2d, v0.4s
	ldr	q3, [sp, #224]                  ; 16-byte Folded Reload
	fmul.2d	v2, v2, v3[0]
	ldr	x8, [sp, #208]                  ; 8-byte Folded Reload
	add	x9, x8, x28, lsl #2
	fmul.2d	v0, v0, v3[0]
	ldr	q4, [sp, #128]                  ; 16-byte Folded Reload
	fadd.2d	v0, v4, v0
	fadd.2d	v2, v4, v2
	fcvtn	v2.2s, v2.2d
	fcvtn2	v2.4s, v0.2d
	str	q2, [x9]
	lsl	x8, x22, #2
	fcvtl	v0.2d, v1.2s
	fcvtl2	v1.2d, v1.4s
	fmul.2d	v0, v0, v3[0]
	fmul.2d	v1, v1, v3[0]
	fadd.2d	v1, v4, v1
	fadd.2d	v0, v4, v0
	fcvtn	v0.2s, v0.2d
	fcvtn2	v0.4s, v1.2d
	str	q0, [x9, x8]
	ldp	q0, q1, [sp, #304]
	fcvtl	v2.2d, v0.2s
	fcvtl2	v0.2d, v0.4s
	fmul.2d	v2, v2, v3[0]
	fmul.2d	v0, v0, v3[0]
	fadd.2d	v0, v4, v0
	fadd.2d	v2, v4, v2
	fcvtn	v2.2s, v2.2d
	fcvtn2	v2.4s, v0.2d
	ldp	x12, x11, [sp, #104]            ; 16-byte Folded Reload
	str	q2, [x9, x11]
	fcvtl	v0.2d, v1.2s
	fcvtl2	v1.2d, v1.4s
	fmul.2d	v0, v0, v3[0]
	fmul.2d	v1, v1, v3[0]
	fadd.2d	v1, v4, v1
	fadd.2d	v0, v4, v0
	fcvtn	v0.2s, v0.2d
	fcvtn2	v0.4s, v1.2d
	str	q0, [x9, x12]
	ldr	x10, [sp, #184]                 ; 8-byte Folded Reload
	add	x10, x9, x10, lsl #2
	ldp	q0, q1, [sp, #336]
	fcvtl	v2.2d, v0.2s
	fcvtl2	v0.2d, v0.4s
	fmul.2d	v2, v2, v3[0]
	fmul.2d	v0, v0, v3[0]
	fadd.2d	v0, v4, v0
	fadd.2d	v2, v4, v2
	fcvtn	v2.2s, v2.2d
	fcvtn2	v2.4s, v0.2d
	str	q2, [x10]
	fcvtl	v0.2d, v1.2s
	fcvtl2	v1.2d, v1.4s
	fmul.2d	v0, v0, v3[0]
	fmul.2d	v1, v1, v3[0]
	fadd.2d	v1, v4, v1
	fadd.2d	v0, v4, v0
	fcvtn	v0.2s, v0.2d
	fcvtn2	v0.4s, v1.2d
	str	q0, [x10, x8]
	ldp	q0, q1, [sp, #368]
	fcvtl	v2.2d, v0.2s
	fcvtl2	v0.2d, v0.4s
	fmul.2d	v2, v2, v3[0]
	fmul.2d	v0, v0, v3[0]
	fadd.2d	v0, v4, v0
	fadd.2d	v2, v4, v2
	fcvtn	v2.2s, v2.2d
	fcvtn2	v2.4s, v0.2d
	str	q2, [x10, x11]
	fcvtl	v0.2d, v1.2s
	fcvtl2	v1.2d, v1.4s
	fmul.2d	v0, v0, v3[0]
	fmul.2d	v1, v1, v3[0]
	fadd.2d	v1, v4, v1
	fadd.2d	v0, v4, v0
	fcvtn	v0.2s, v0.2d
	fcvtn2	v0.4s, v1.2d
	str	q0, [x10, x12]
	ldr	x10, [sp, #152]                 ; 8-byte Folded Reload
	add	x10, x9, x10
	ldp	q0, q1, [sp, #400]
	fcvtl	v2.2d, v0.2s
	fcvtl2	v0.2d, v0.4s
	fmul.2d	v2, v2, v3[0]
	fmul.2d	v0, v0, v3[0]
	fadd.2d	v0, v4, v0
	fadd.2d	v2, v4, v2
	fcvtn	v2.2s, v2.2d
	fcvtn2	v2.4s, v0.2d
	str	q2, [x10]
	fcvtl	v0.2d, v1.2s
	fcvtl2	v1.2d, v1.4s
	fmul.2d	v0, v0, v3[0]
	fmul.2d	v1, v1, v3[0]
	fadd.2d	v1, v4, v1
	fadd.2d	v0, v4, v0
	fcvtn	v0.2s, v0.2d
	fcvtn2	v0.4s, v1.2d
	str	q0, [x10, x8]
	ldp	q0, q1, [sp, #432]
	fcvtl	v2.2d, v0.2s
	fcvtl2	v0.2d, v0.4s
	fmul.2d	v2, v2, v3[0]
	fmul.2d	v0, v0, v3[0]
	fadd.2d	v0, v4, v0
	fadd.2d	v2, v4, v2
	fcvtn	v2.2s, v2.2d
	fcvtn2	v2.4s, v0.2d
	str	q2, [x10, x11]
	fcvtl	v0.2d, v1.2s
	fcvtl2	v1.2d, v1.4s
	fmul.2d	v0, v0, v3[0]
	fmul.2d	v1, v1, v3[0]
	fadd.2d	v1, v4, v1
	fadd.2d	v0, v4, v0
	fcvtn	v0.2s, v0.2d
	fcvtn2	v0.4s, v1.2d
	str	q0, [x10, x12]
	ldr	x10, [sp, #144]                 ; 8-byte Folded Reload
	add	x9, x9, x10
	ldp	q0, q1, [sp, #464]
	fcvtl	v2.2d, v0.2s
	fcvtl2	v0.2d, v0.4s
	fmul.2d	v2, v2, v3[0]
	fmul.2d	v0, v0, v3[0]
	fadd.2d	v0, v4, v0
	fadd.2d	v2, v4, v2
	fcvtn	v2.2s, v2.2d
	fcvtn2	v2.4s, v0.2d
	str	q2, [x9]
	fcvtl	v0.2d, v1.2s
	fcvtl2	v1.2d, v1.4s
	fmul.2d	v0, v0, v3[0]
	fmul.2d	v1, v1, v3[0]
	fadd.2d	v1, v4, v1
	fadd.2d	v0, v4, v0
	fcvtn	v0.2s, v0.2d
	fcvtn2	v0.4s, v1.2d
	str	q0, [x9, x8]
	ldp	q0, q1, [sp, #496]
	fcvtl	v2.2d, v0.2s
	fcvtl2	v0.2d, v0.4s
	fmul.2d	v2, v2, v3[0]
	fmul.2d	v0, v0, v3[0]
	fadd.2d	v0, v4, v0
	fadd.2d	v2, v4, v2
	fcvtn	v2.2s, v2.2d
	fcvtn2	v2.4s, v0.2d
	str	q2, [x9, x11]
	fcvtl	v0.2d, v1.2s
	fcvtl2	v1.2d, v1.4s
	fmul.2d	v0, v0, v3[0]
	fmul.2d	v1, v1, v3[0]
	fadd.2d	v1, v4, v1
	fadd.2d	v0, v4, v0
	fcvtn	v0.2s, v0.2d
	fcvtn2	v0.4s, v1.2d
	str	q0, [x9, x12]
	ldr	x17, [sp, #264]                 ; 8-byte Folded Reload
LBB1_9:                                 ;   in Loop: Header=BB1_10 Depth=3
	add	x28, x28, #4
	add	x25, x25, #16
	add	x27, x27, #16
	add	x17, x17, #16
	add	x26, x26, #16
	cmp	x28, x22
	b.hs	LBB1_6
LBB1_10:                                ;   Parent Loop BB1_5 Depth=1
                                        ;     Parent Loop BB1_7 Depth=2
                                        ; =>    This Loop Header: Depth=3
                                        ;         Child Loop BB1_14 Depth 4
	str	x17, [sp, #264]                 ; 8-byte Folded Spill
	add	x1, sp, #272
	ldr	x0, [sp, #248]                  ; 8-byte Folded Reload
	bl	_zfp_decode_block_float_3
	ldr	x8, [sp, #256]                  ; 8-byte Folded Reload
	cmp	x8, #4
	b.lo	LBB1_13
; %bb.11:                               ;   in Loop: Header=BB1_10 Depth=3
	ldr	x8, [sp, #216]                  ; 8-byte Folded Reload
	cmp	x8, #4
	b.lo	LBB1_13
; %bb.12:                               ;   in Loop: Header=BB1_10 Depth=3
	sub	x8, x22, x28
	cmp	x8, #3
	b.hi	LBB1_8
LBB1_13:                                ;   in Loop: Header=BB1_10 Depth=3
	mov	x8, #0                          ; =0x0
	mov	x9, #0                          ; =0x0
	orr	x10, x28, #0x1
	orr	x11, x28, #0x2
	orr	x12, x28, #0x3
	ldr	x13, [sp, #120]                 ; 8-byte Folded Reload
	ldr	q1, [sp, #160]                  ; 16-byte Folded Reload
	ldr	q3, [sp, #224]                  ; 16-byte Folded Reload
	ldp	x16, x15, [sp, #192]            ; 16-byte Folded Reload
	ldr	x17, [sp, #264]                 ; 8-byte Folded Reload
LBB1_14:                                ;   Parent Loop BB1_5 Depth=1
                                        ;     Parent Loop BB1_7 Depth=2
                                        ;       Parent Loop BB1_10 Depth=3
                                        ; =>      This Inner Loop Header: Depth=4
	add	x14, x27, x8
	ldur	s0, [x13, #-32]
	fcvt	d0, s0
	fmul	d0, d0, d3
	fadd	d0, d0, d1
	fcvt	s0, d0
	stur	s0, [x14, #-12]
	cmp	x10, x22
	b.hs	LBB1_18
; %bb.15:                               ;   in Loop: Header=BB1_14 Depth=4
	ldur	s0, [x13, #-28]
	fcvt	d0, s0
	fmul	d0, d0, d3
	fadd	d0, d0, d1
	fcvt	s0, d0
	stur	s0, [x14, #-8]
	cmp	x11, x22
	b.hs	LBB1_18
; %bb.16:                               ;   in Loop: Header=BB1_14 Depth=4
	ldur	s0, [x13, #-24]
	fcvt	d0, s0
	fmul	d0, d0, d3
	fadd	d0, d0, d1
	fcvt	s0, d0
	add	x14, x27, x8
	stur	s0, [x14, #-4]
	cmp	x12, x22
	b.hs	LBB1_18
; %bb.17:                               ;   in Loop: Header=BB1_14 Depth=4
	ldur	s0, [x13, #-20]
	fcvt	d0, s0
	fmul	d0, d0, d3
	fadd	d0, d0, d1
	fcvt	s0, d0
	str	s0, [x27, x8]
LBB1_18:                                ;   in Loop: Header=BB1_14 Depth=4
	cmp	x19, x21
	b.hs	LBB1_33
; %bb.19:                               ;   in Loop: Header=BB1_14 Depth=4
	add	x14, x25, x8
	ldur	s0, [x13, #-16]
	fcvt	d0, s0
	fmul	d0, d0, d3
	fadd	d0, d0, d1
	fcvt	s0, d0
	stur	s0, [x14, #-12]
	cmp	x10, x22
	b.hs	LBB1_23
; %bb.20:                               ;   in Loop: Header=BB1_14 Depth=4
	ldur	s0, [x13, #-12]
	fcvt	d0, s0
	fmul	d0, d0, d3
	fadd	d0, d0, d1
	fcvt	s0, d0
	stur	s0, [x14, #-8]
	cmp	x11, x22
	b.hs	LBB1_23
; %bb.21:                               ;   in Loop: Header=BB1_14 Depth=4
	ldur	s0, [x13, #-8]
	fcvt	d0, s0
	fmul	d0, d0, d3
	fadd	d0, d0, d1
	fcvt	s0, d0
	add	x14, x25, x8
	stur	s0, [x14, #-4]
	cmp	x12, x22
	b.hs	LBB1_23
; %bb.22:                               ;   in Loop: Header=BB1_14 Depth=4
	ldur	s0, [x13, #-4]
	fcvt	d0, s0
	fmul	d0, d0, d3
	fadd	d0, d0, d1
	fcvt	s0, d0
	str	s0, [x25, x8]
LBB1_23:                                ;   in Loop: Header=BB1_14 Depth=4
	cmp	x15, x21
	b.hs	LBB1_33
; %bb.24:                               ;   in Loop: Header=BB1_14 Depth=4
	add	x14, x26, x8
	ldr	s0, [x13]
	fcvt	d0, s0
	fmul	d0, d0, d3
	fadd	d0, d0, d1
	fcvt	s0, d0
	stur	s0, [x14, #-8]
	cmp	x10, x22
	b.hs	LBB1_28
; %bb.25:                               ;   in Loop: Header=BB1_14 Depth=4
	ldr	s0, [x13, #4]
	fcvt	d0, s0
	fmul	d0, d0, d3
	fadd	d0, d0, d1
	fcvt	s0, d0
	stur	s0, [x14, #-4]
	cmp	x11, x22
	b.hs	LBB1_28
; %bb.26:                               ;   in Loop: Header=BB1_14 Depth=4
	ldr	s0, [x13, #8]
	fcvt	d0, s0
	fmul	d0, d0, d3
	fadd	d0, d0, d1
	fcvt	s0, d0
	str	s0, [x26, x8]
	cmp	x12, x22
	b.hs	LBB1_28
; %bb.27:                               ;   in Loop: Header=BB1_14 Depth=4
	ldr	s0, [x13, #12]
	fcvt	d0, s0
	fmul	d0, d0, d3
	fadd	d0, d0, d1
	fcvt	s0, d0
	add	x14, x26, x8
	str	s0, [x14, #4]
LBB1_28:                                ;   in Loop: Header=BB1_14 Depth=4
	cmp	x16, x21
	b.hs	LBB1_33
; %bb.29:                               ;   in Loop: Header=BB1_14 Depth=4
	ldr	s0, [x13, #16]
	fcvt	d0, s0
	fmul	d0, d0, d3
	fadd	d0, d0, d1
	fcvt	s0, d0
	str	s0, [x17, x8]
	cmp	x10, x22
	b.hs	LBB1_33
; %bb.30:                               ;   in Loop: Header=BB1_14 Depth=4
	ldr	s0, [x13, #20]
	fcvt	d0, s0
	fmul	d0, d0, d3
	fadd	d0, d0, d1
	fcvt	s0, d0
	add	x14, x17, x8
	str	s0, [x14, #4]
	cmp	x11, x22
	b.hs	LBB1_33
; %bb.31:                               ;   in Loop: Header=BB1_14 Depth=4
	ldr	s0, [x13, #24]
	fcvt	d0, s0
	fmul	d0, d0, d3
	fadd	d0, d0, d1
	fcvt	s0, d0
	str	s0, [x14, #8]
	cmp	x12, x22
	b.hs	LBB1_33
; %bb.32:                               ;   in Loop: Header=BB1_14 Depth=4
	ldr	s0, [x13, #28]
	fcvt	d0, s0
	fmul	d0, d0, d3
	fadd	d0, d0, d1
	fcvt	s0, d0
	add	x14, x17, x8
	str	s0, [x14, #12]
LBB1_33:                                ;   in Loop: Header=BB1_14 Depth=4
	cmp	x9, #2
	b.hi	LBB1_9
; %bb.34:                               ;   in Loop: Header=BB1_14 Depth=4
	add	x9, x9, #1
	add	x13, x13, #64
	add	x8, x8, x23
	add	x14, x9, x24
	cmp	x14, x20
	b.lo	LBB1_14
	b	LBB1_9
LBB1_35:
	mov	x8, #0                          ; =0x0
LBB1_36:                                ; =>This Inner Loop Header: Depth=1
	add	x8, x8, #4
	cmp	x8, x20
	b.lo	LBB1_36
	b	LBB1_41
LBB1_37:
	mov	x8, #0                          ; =0x0
LBB1_38:                                ; =>This Loop Header: Depth=1
                                        ;     Child Loop BB1_39 Depth 2
	mov	x9, #0                          ; =0x0
LBB1_39:                                ;   Parent Loop BB1_38 Depth=1
                                        ; =>  This Inner Loop Header: Depth=2
	add	x9, x9, #4
	cmp	x9, x21
	b.lo	LBB1_39
; %bb.40:                               ;   in Loop: Header=BB1_38 Depth=1
	add	x8, x8, #4
	cmp	x8, x20
	b.lo	LBB1_38
LBB1_41:
	ldr	x19, [sp, #248]                 ; 8-byte Folded Reload
	mov	x0, x19
	bl	_zfp_stream_bit_stream
	bl	_stream_align
	mov	x0, x19
	bl	_zfp_stream_bit_stream
	bl	_stream_size
	ldur	x8, [x29, #-96]
Lloh9:
	adrp	x9, ___stack_chk_guard@GOTPAGE
Lloh10:
	ldr	x9, [x9, ___stack_chk_guard@GOTPAGEOFF]
Lloh11:
	ldr	x9, [x9]
	cmp	x9, x8
	b.ne	LBB1_43
; %bb.42:
	add	sp, sp, #544
	ldp	x29, x30, [sp, #80]             ; 16-byte Folded Reload
	ldp	x20, x19, [sp, #64]             ; 16-byte Folded Reload
	ldp	x22, x21, [sp, #48]             ; 16-byte Folded Reload
	ldp	x24, x23, [sp, #32]             ; 16-byte Folded Reload
	ldp	x26, x25, [sp, #16]             ; 16-byte Folded Reload
	ldp	x28, x27, [sp], #96             ; 16-byte Folded Reload
	ret
LBB1_43:
	bl	___stack_chk_fail
	.loh AdrpLdrGotLdr	Lloh6, Lloh7, Lloh8
	.loh AdrpLdrGotLdr	Lloh9, Lloh10, Lloh11
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
