/* player_sprites.c: drawing Barry and the dizzy stars.
   Part of game.c (one translation unit); not compiled on its own. */
#pragma codesize (push, 200)
void draw_barry_at(int sx, unsigned char sy, unsigned char f, unsigned char face, unsigned char band) {
    const unsigned char* tl;
    unsigned char col, row, tile, attr, dx;
    /* left-facing frames have their own tiles (Barry's two sides differ), so no hardware flip */
    if (face) tl = f == 0 ? barry_idle_left : f == 1 ? barry_run1_left : f == 2 ? barry_run2_left : f == 3 ? barry_jump_left : f == 4 ? barry_bark_left : barry_hurt_left;
    else tl = f == 0 ? barry_idle : f == 1 ? barry_run1 : f == 2 ? barry_run2 : f == 3 ? barry_jump : f == 4 ? barry_bark : barry_hurt;
    /* bandana power-up: an 8x8 overlay sprite queued first so it sits in front of Barry's tiles
       (with the duck it is the same sprite; SP1 colour 3 is switched to purple, see band_col) */
    if (band) {
        dx = face ? BAND_XL : BAND_X;
        if (sx + dx >= 0 && sx + dx <= 255) spr(sx + dx, sy + BAND_Y, face ? barry_band_l[f] : barry_band[f], coat ? coat - 1 : 1);
    }
    for (row = 0; row < 2; ++row) {
        for (col = 0; col < 3; ++col) {
            tile = tl[row * 3 + col]; attr = 0;
            if (row == 1 && col == 1) attr = 1;
            if (coat) attr = coat - 1;
            dx = col << 3;
            if (sx + dx >= 0 && sx + dx <= 255) spr(sx + dx, sy + (row << 3), tile, attr);
        }
    }
}
#pragma codesize (pop)

/* two dizzy stars circling over Barry's head (sx, sy = his top-left on screen) */
void draw_stars(int sx, unsigned char sy) {
    unsigned char n, ph;
    int xx;
    if (sy < 36) return;
    for (n = 0; n < 2; ++n) {
        ph = ((frame_cnt >> 1) + (n << 4)) & 31;
        xx = sx + (facing ? 4 : 12) + (int)crow_wave[ph] - 12;
        if (xx < 0 || xx > 248) continue;
        spr(xx, sy - 9 + (crow_wave[(ph + 8) & 31] >> 2), STAR_TILE, 3);
    }
}
