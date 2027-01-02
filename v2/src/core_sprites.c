/* core_sprites.c: sprite and metasprite helpers.
   Part of game.c (one translation unit); not compiled on its own. */
/* ------------------------------------------------------------------ sprites */
/* hot helpers take their arguments in zero-page globals (cc65 stack arguments are slow) */
#pragma codesize (push, 200)
void spr_q(void) {
    if (oam_i == 0 || q_t == 0) return;          /* tile 0 is blank: no slot for it */
    /* the C version compiled to ~100 cycles of pointer arithmetic; this runs for every sprite, every frame */
    __asm__("ldy %v", oam_i);
    __asm__("lda %v", q_y); __asm__("sec"); __asm__("sbc #1"); __asm__("sta $0200,y");
    __asm__("lda %v", q_t); __asm__("sta $0201,y");
    __asm__("lda %v", q_a); __asm__("sta $0202,y");
    __asm__("lda %v", q_x); __asm__("sta $0203,y");
    __asm__("tya"); __asm__("clc"); __asm__("adc #4"); __asm__("sta %v", oam_i);
}
#pragma codesize (pop)
#define spr(X, Y, T, A) (q_x = (X), q_y = (Y), q_t = (T), q_a = (A), spr_q())
#pragma codesize (push, 200)
void finish_oam(void) { while (oam_i) { OAM[oam_i] = 0xF0; oam_i += 4; } }
#pragma codesize (pop)
/* 16 pixel wide metasprite, h = 1 or 2 tile rows; attr bit6 = h-flip, bit7 = v-flip */
#pragma codesize (push, 100)
#pragma codesize (push, 200)
void draw_meta(int sx, unsigned char sy, const unsigned char* tl, unsigned char rows, unsigned char attr) {
    unsigned char a, b, c, d;
    if (sy >= 240) return;
    if ((unsigned int)sx <= 247) {                    /* fully on screen: no per-side checks (the common case) */
        if (attr & 0x40) { a = tl[1]; b = tl[0]; } else { a = tl[0]; b = tl[1]; }
        q_a = attr; q_x = (unsigned char)sx; q_y = sy;
        if (rows == 2) {
            if (attr & 0x40) { c = tl[3]; d = tl[2]; } else { c = tl[2]; d = tl[3]; }
            if (attr & 0x80) { t = a; a = c; c = t; t = b; b = d; d = t; }
            q_t = a; spr_q(); q_t = b; q_x += 8; spr_q();
            q_y = sy + 8; q_t = d; spr_q(); q_t = c; q_x = (unsigned char)sx; spr_q();
        } else { q_t = a; spr_q(); q_t = b; q_x += 8; spr_q(); }
        return;
    }
    if (sx < -15 || sx > 255) return;
    if (attr & 0x40) { a = tl[1]; b = tl[0]; } else { a = tl[0]; b = tl[1]; }
    if (rows == 2) {
        if (attr & 0x40) { c = tl[3]; d = tl[2]; } else { c = tl[2]; d = tl[3]; }
        if (attr & 0x80) { t = a; a = c; c = t; t = b; b = d; d = t; }
    }
    q_a = attr;
    if (sx >= 0) { q_x = sx; q_y = sy; q_t = a; spr_q(); if (rows == 2) { q_y = sy + 8; q_t = c; spr_q(); } }
    if (sx + 8 <= 255) { q_x = sx + 8; q_y = sy; q_t = b; spr_q(); if (rows == 2) { q_y = sy + 8; q_t = d; spr_q(); } }
}
/* the white shine of a creature: only its top 8 rows (2 tiles); blank tiles are skipped by spr_q */
void draw_shine(int sx, unsigned char sy, const unsigned char* tl, unsigned char attr) {
    unsigned char a, b;
    if (sx < -15 || sx > 255 || sy >= 240) return;
    if (attr & 0x40) { a = tl[1]; b = tl[0]; } else { a = tl[0]; b = tl[1]; }
    if (attr & 0x80) sy += 8;
    q_a = attr; q_y = sy;
    if (sx >= 0) { q_x = sx; q_t = a; spr_q(); }
    if (sx + 8 <= 255) { q_x = sx + 8; q_t = b; spr_q(); }
}
#pragma codesize (pop)
#pragma codesize (pop)
