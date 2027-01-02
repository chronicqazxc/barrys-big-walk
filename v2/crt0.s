; Barry's Big Walk - startup, NMI (OAM DMA, VRAM column/buffer updates, sprite-0 split), pad read
.include "zeropage.inc"
.import _main, copydata, zerobss
.export __STARTUP__ : absolute = 1
.export _exit
.export _strip_chr, _top_chr
.export _nmi_wait, _nmi_ctrl, _nmi_mask, _nmi_split, _scroll_lo, _scroll_hi, _frame_cnt
.export _col_pending, _col_addr_hi, _col_addr_lo, _col_buf, _attr_buf, _attr_addr_hi, _attr_addr_lo
.export _vbuf, _vbuf_len
.export _wait_frame, _pad_poll, _map_copy, _chr_set, _mc_pages, _mc_to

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
    .byte 8          ; 8 x 16KB PRG = 128KB (96KB map data + 32KB program)
    .byte 16         ; 16 x 8KB CHR = 128KB (see artpack.py for the layout)
    .byte $42        ; mapper 4 (MMC3), 8KB work RAM at $6000
    .byte $00
    .byte 1          ; 1 x 8KB PRG RAM
    .res 7, 0

; map data fills 8KB banks 0..11; the program is banks 12..15 ($8000-$FFFF, 14 and 15 fixed)
.segment "MAPS"
    .incbin "build/maps.bin"

.segment "FIXED"
; power-on: only $E000-$FFFF is certain, so the mapper is set up here
mmc3_reset:
    sei
    cld
    ldx #0
@r:
    stx $8000
    lda mmc3_init,x
    sta $8001
    inx
    cpx #8
    bne @r
    lda #0
    sta $A000        ; vertical mirroring
    sta $E000        ; mapper IRQ off
    lda #$80
    sta $A001        ; work RAM on
    jmp reset
mmc3_init:
    .byte 0, 2, 4, 5, 6, 7, 12, 13

; void __fastcall__ chr_set(unsigned char first)  ; the four 1KB banks of $1000-$1FFF (4 = sprites, 8 = title)
_chr_set:
    ldx #2
@c:
    stx $8000
    sta $8001
    clc
    adc #1
    inx
    cpx #6
    bne @c
    rts

; void __fastcall__ map_copy(unsigned int page)  ; copies _mc_pages pages of bank data to $6000 + _mc_to * 256.
; Runs from the fixed bank with NMI off: bank 12 is swapped out of $8000 while it works.
_map_copy:
    sta tmp1          ; page low
    stx tmp2          ; page high
    and #$1F          ; page inside the 8KB bank
    ora #$80
    sta ptr1+1
    ldx #5
@s:
    lsr tmp2
    ror tmp1
    dex
    bne @s
    lda #0
    sta ptr1
    sta ptr2
    lda #$60
    clc
    adc _mc_to
    sta ptr2+1
    lda #6
    sta $8000
    lda tmp1
    sta $8001
    ldx _mc_pages
    ldy #0
@b:
    lda (ptr1),y
    sta (ptr2),y
    iny
    bne @b
    inc ptr2+1
    inc ptr1+1
    lda ptr1+1
    cmp #$A0
    bne @n
    lda #$80
    sta ptr1+1
    inc tmp1
    lda #6
    sta $8000
    lda tmp1
    sta $8001
@n:
    dex
    bne @b
    lda #6
    sta $8000
    lda #12
    sta $8001
    rts

.segment "BSS"
_nmi_wait:    .res 1
_nmi_ctrl:    .res 1
_nmi_mask:    .res 1
_nmi_split:   .res 1
_strip_chr:   .res 1     ; title only: background CHR set below the split (0 = no swap)
_top_chr:     .res 1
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
_mc_pages:    .res 1
_mc_to:       .res 1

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
    cli              ; only the MMC3 scanline IRQ is ever enabled (APU and DMC IRQs are off)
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
    lda _strip_chr
    beq @nochr
    lda #0           ; back to the top part's tiles (MMC3 R0, R1)
    sta $8000
    lda _top_chr
    sta $8001
    lda #1
    sta $8000
    lda _top_chr
    clc
    adc #2
    sta $8001
@nochr:
    lda _nmi_split
    beq @nosplit
    ; HUD part: scroll 0, nametable 0
    lda _nmi_ctrl
    and #$FC
    sta PPUCTRL
    lda #0
    sta PPUSCROLL
    sta PPUSCROLL
    ; the MMC3 scanline counter calls irq below the HUD (no CPU time wasted waiting for the beam)
    lda _nmi_split   ; the split line (24 = under the HUD; the title uses a lower one)
    sta $C000        ; latch
    sta $C001        ; reload at the next scanline
    sta $E001        ; enable
    jmp @done
@nosplit:
    sta $E000        ; no split: scanline IRQ off (A = 0 here)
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
    rti

; below the HUD: switch to the level's scroll
irq:
    pha
    sta $E000        ; acknowledge, and off until the next NMI
    lda _nmi_ctrl
    and #$FC
    ora _scroll_hi
    sta PPUCTRL
    lda _scroll_lo
    sta PPUSCROLL
    lda #0
    sta PPUSCROLL
    lda _strip_chr
    beq @done
    lda #0
    sta $8000
    lda _strip_chr
    sta $8001
    lda #1
    sta $8000
    lda _strip_chr
    clc
    adc #2
    sta $8001
@done:
    pla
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
    .word nmi, mmc3_reset, irq

.segment "CHARS"
    .incbin "build/chr.bin"
