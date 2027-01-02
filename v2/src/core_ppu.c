/* core_ppu.c: PPU helpers, palette, text, VRAM buffer.
   Part of game.c (one translation unit); not compiled on its own. */
/* ------------------------------------------------------------------ PPU helpers */
void frame(void) {
    music_tick(); sfx_tick();
    wait_frame();
    pad_old = pad; pad = pad_poll(); pad_new = pad & (pad ^ pad_old);
}
void chr_bg(unsigned char u);
void ppu_off(void) {
    nmi_mask = 0; nmi_split = 0; wait_frame(); PPUCTRL = 0; chr_set(SPR_UNIT0);
    if (strip_chr) { strip_chr = 0; chr_bg(TITLE_UNIT); }
}
void ppu_on(void) { t = PPUSTATUS; PPUCTRL = nmi_ctrl; nmi_mask = 0x1E; frame(); }
void vram_adr(unsigned int a) { PPUADDR = a >> 8; PPUADDR = (unsigned char)a; }
/* CHR-ROM data (metatile tables, screens) is read through $2007 with rendering off: n bytes from $1000 */
void ppu_read(unsigned char* d, unsigned int n) { vram_adr(0x1000); t = PPUDATA; do { *d++ = PPUDATA; } while (--n); }
/* background CHR set: two 2 KB banks at $0000 (MMC3 R0/R1), u in 1 KB units */
void chr_bg(unsigned char u) {
    *(volatile unsigned char*)0x8000 = 0; *(volatile unsigned char*)0x8001 = u;
    *(volatile unsigned char*)0x8000 = 1; *(volatile unsigned char*)0x8001 = u + 2;
}
void clear_nt(void) {
    unsigned int n;
    vram_adr(0x2000);
    for (n = 0; n < 0x800; ++n) PPUDATA = 0;
}
#pragma codesize (push, 100)
void load_pal(const unsigned char* p) {
    vram_adr(0x3F00);
    for (k = 0; k < 32; ++k) PPUDATA = p[k];
    vram_adr(0);
}
#pragma codesize (pop)
#pragma codesize (push, 100)
void put_str(unsigned int adr, const char* s) {
    vram_adr(adr);
    while (*s) PPUDATA = *s++;
}
#pragma codesize (pop)
void hide_sprites(void) { k = 0; do { OAM[k] = 0xF0; k += 4; } while (k); }
void wait_frames(unsigned char n) { while (n--) frame(); }
void vb_begin(unsigned int adr, unsigned char len) {
    vbuf[vbuf_len++] = adr >> 8; vbuf[vbuf_len++] = (unsigned char)adr; vbuf[vbuf_len++] = len;
}
void vb_byte(unsigned char b) { vbuf[vbuf_len++] = b; }
