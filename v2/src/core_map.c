/* core_map.c: level map in work RAM, tile access, column streaming.
   Part of game.c (one translation unit); not compiled on its own. */
/* ------------------------------------------------------------------ level map */
/* the current map is a copy in work RAM, so bumped boxes and eaten carrots are written straight into it */
unsigned char get_tile_q(void) { return lv_rows[q_r][q_c]; }   /* q_c, q_r */
#define get_tile(C, R) (q_c = (C), q_r = (R), get_tile_q())
#pragma codesize (push, 200)
unsigned char tile_q(void) {        /* q_px, q_py (world pixels) */
    if (q_py < 32 || q_py >= 240) return MT_SKY;
    q_c = q_px >> 4;
    if (q_c >= lv_w || (q_px >> 8) >= 16) return MT_STONE;
    q_r = ((unsigned char)q_py >> 4) - 2;
    return get_tile_q();
}
#pragma codesize (pop)
#define tile_at(X, Y) (q_px = (X), q_py = (Y), tile_q())
#pragma codesize (push, 100)
void set_tile(unsigned char c, unsigned char r, unsigned char v) {
    unsigned int adr;
    static unsigned char* p;
    static unsigned char a;
    lv_rows[r][c] = v;
    if (vbuf_len > 50) return;
    adr = ((c & 16) ? 0x2400 : 0x2000) + ((unsigned int)(r + 2) << 6) + ((c & 15) << 1);
    vb_begin(adr, 2); vb_byte(mt_tl[v]); vb_byte(mt_tr[v]);
    vb_begin(adr + 32, 2); vb_byte(mt_bl[v]); vb_byte(mt_br[v]);
    /* the colours too: one attribute byte holds this cell and three neighbours */
    p = lv_rows[r & 0xFE] + (c & 0xFE);
    a = mt_pal[p[0]] | (mt_pal[p[1]] << 2);
    if ((r | 1) < 13) { p += lv_w; a |= (mt_pal[p[0]] << 4) | (mt_pal[p[1]] << 6); }
    vb_begin(((c & 16) ? 0x27C8 : 0x23C8) + ((r >> 1) << 3) + ((c & 15) >> 1), 1); vb_byte(a);
}
#pragma codesize (pop)
unsigned char pal_a[14], pal_b[14];
const unsigned char* lv_map;
/* column streaming is split in two halves (tiles, then attributes) to stay inside one frame each */
#pragma codesize (push, 200)
void build_col_tiles(unsigned char col) {
    static const unsigned char* bp;
    static unsigned char r, m, j;
    col_addr_hi = (col & 16) ? 0x24 : 0x20; col_addr_lo = 0x80 + ((col & 15) << 1);
    bp = lv_map + col;
    for (r = 0, j = 0; r < 13; ++r, j += 2) {
        m = *bp;
        col_buf[j] = mt_tl[m]; col_buf[j + 1] = mt_bl[m];
        col_buf[26 + j] = mt_tr[m]; col_buf[27 + j] = mt_br[m];
        bp += lv_w;
    }
}
#pragma codesize (pop)
#pragma codesize (push, 200)
void build_col_attr(unsigned char col) {
    static const unsigned char* bp;
    static unsigned char r, j;
    attr_addr_hi = (col & 16) ? 0x27 : 0x23; attr_addr_lo = 0xC8 + ((col & 15) >> 1);
    bp = lv_map + (col & 0xFE);
    for (r = 0; r < 13; ++r) { pal_a[r] = mt_pal[bp[0]]; pal_b[r] = mt_pal[bp[1]]; bp += lv_w; }
    for (r = 0, j = 0; r < 7; ++r, j += 2) {
        attr_buf[r] = pal_a[j] | (pal_b[j] << 2) | (pal_a[j + 1] << 4) | (pal_b[j + 1] << 6);
    }
}
#pragma codesize (pop)
void build_col(unsigned char col) { build_col_tiles(col); build_col_attr(col); }
#pragma codesize (push, 100)
void write_col_direct(void) {
    PPUCTRL = 0x04;
    vram_adr(((unsigned int)col_addr_hi << 8) | col_addr_lo);
    for (k = 0; k < 26; ++k) PPUDATA = col_buf[k];
    vram_adr(((unsigned int)col_addr_hi << 8) | (col_addr_lo + 1));
    for (k = 26; k < 52; ++k) PPUDATA = col_buf[k];
    PPUCTRL = 0;
    for (k = 0; k < 7; ++k) {
        vram_adr(((unsigned int)attr_addr_hi << 8) | (attr_addr_lo + (k << 3)));
        PPUDATA = attr_buf[k];
    }
}
#pragma codesize (pop)
