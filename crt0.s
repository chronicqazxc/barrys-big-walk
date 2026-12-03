; Barry's Big Walk - startup, NMI (OAM DMA, VRAM column/buffer updates, sprite-0 split), pad read
.include "zeropage.inc"
.import _main, copydata, zerobss
.export __STARTUP__ : absolute = 1
.export _exit
.export _nmi_wait, _nmi_ctrl, _nmi_mask, _nmi_split, _scroll_lo, _scroll_hi, _frame_cnt
.export _col_pending, _col_addr_hi, _col_addr_lo, _col_buf, _attr_buf, _attr_addr_hi, _attr_addr_lo
.export _vbuf, _vbuf_len
.export _wait_frame, _pad_poll

PPUCTRL   = $2000
PPUMASK   = $2001
PPUSTATUS = $2002
OAMADDR   = $2003
PPUSCROLL = $2005
PPUADDR   = $2006
PPUDATA   = $2007
OAMDMA    = $4014

.segment "HEADER"
    .byte "NES", $1A
    .byte 2          ; 2 x 16KB PRG
    .byte 1          ; 1 x 8KB CHR
    .byte $01        ; mapper 0 (NROM), vertical mirroring
    .byte $00
    .res 8, 0

.segment "BSS"
_nmi_wait:    .res 1
_nmi_ctrl:    .res 1
_nmi_mask:    .res 1
_nmi_split:   .res 1
_scroll_lo:   .res 1
_scroll_hi:   .res 1
_frame_cnt:   .res 1
_col_pending: .res 1
_col_addr_hi: .res 1
_col_addr_lo: .res 1
_attr_addr_hi:.res 1
_attr_addr_lo:.res 1
_col_buf:     .res 52
_attr_buf:    .res 7
_vbuf_len:    .res 1
_vbuf:        .res 64

.segment "STARTUP"
reset:
    sei
    cld
    ldx #$40
    stx $4017
    ldx #$FF
    txs
    inx
    stx PPUCTRL
    stx PPUMASK
    stx $4010
    bit PPUSTATUS
@vb1:
    bit PPUSTATUS
    bpl @vb1
    lda #0
@clr:
    sta $0000,x
    sta $0100,x
    sta $0300,x
    sta $0400,x
    sta $0500,x
    sta $0600,x
    sta $0700,x
    inx
    bne @clr
    lda #$F0
@oam:
    sta $0200,x
    inx
    bne @oam
@vb2:
    bit PPUSTATUS
    bpl @vb2
    jsr zerobss
    jsr copydata
    lda #<$0800
    sta c_sp
    lda #>$0800
    sta c_sp+1
    jsr _main
_exit:
    jmp _exit

nmi:
    pha
    txa
    pha
    tya
    pha
    lda _nmi_wait
    bne :+
    jmp @lag
:
    lda #0
    sta OAMADDR
    lda #$02
    sta OAMDMA
    lda _col_pending
    beq @nocol
    lda _nmi_ctrl
    ora #$04
    sta PPUCTRL
    lda _col_addr_hi
    sta PPUADDR
    lda _col_addr_lo
    sta PPUADDR
    ldx #0
@c1:
    lda _col_buf,x
    sta PPUDATA
    inx
    cpx #26
    bne @c1
    lda _col_addr_hi
    sta PPUADDR
    ldy _col_addr_lo
    iny
    sty PPUADDR
@c2:
    lda _col_buf,x
    sta PPUDATA
    inx
    cpx #52
    bne @c2
    lda _nmi_ctrl
    sta PPUCTRL
    ldx #0
    ldy _attr_addr_lo
@at:
    lda _attr_addr_hi
    sta PPUADDR
    sty PPUADDR
    lda _attr_buf,x
    sta PPUDATA
    tya
    clc
    adc #8
    tay
    inx
    cpx #7
    bne @at
    lda #0
    sta _col_pending
@nocol:
    ldx #0
@vb:
    cpx _vbuf_len
    beq @vdone
    lda _vbuf,x
    sta PPUADDR
    inx
    lda _vbuf,x
    sta PPUADDR
    inx
    ldy _vbuf,x
    inx
@vd:
    lda _vbuf,x
    sta PPUDATA
    inx
    dey
    bne @vd
    jmp @vb
@vdone:
    lda #0
    sta _vbuf_len
    sta _nmi_wait
@lag:
    lda _nmi_mask
    sta PPUMASK
    inc _frame_cnt
    lda _nmi_split
    beq @nosplit
    ; HUD part: scroll 0, nametable 0
    lda _nmi_ctrl
    and #$FC
    sta PPUCTRL
    lda #0
    sta PPUSCROLL
    sta PPUSCROLL
@w0:
    bit PPUSTATUS
    bvs @w0
    ldx #0
    ldy #10
@w1:
    bit PPUSTATUS
    bvs @hit
    dex
    bne @w1
    dey
    bne @w1
    jmp @done
@hit:
    lda _nmi_ctrl
    and #$FC
    ora _scroll_hi
    sta PPUCTRL
    lda _scroll_lo
    sta PPUSCROLL
    lda #0
    sta PPUSCROLL
    jmp @done
@nosplit:
    lda _nmi_ctrl
    and #$FC
    ora _scroll_hi
    sta PPUCTRL
    lda _scroll_lo
    sta PPUSCROLL
    lda #0
    sta PPUSCROLL
@done:
    pla
    tay
    pla
    tax
    pla
irq:
    rti

; void wait_frame(void)
_wait_frame:
    lda #1
    sta _nmi_wait
@w:
    lda _nmi_wait
    bne @w
    rts

; unsigned char pad_poll(void)  bits: A B Sel St U D L R (A = $80)
_pad_poll:
    lda #1
    sta $4016
    lda #0
    sta $4016
    ldx #8
@p:
    lda $4016
    and #3
    cmp #1
    rol tmp1
    dex
    bne @p
    lda tmp1
    ldx #0
    rts

.segment "VECTORS"
    .word nmi, reset, irq

.segment "CHARS"
    .incbin "build/chr.bin"
