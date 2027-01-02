/* player_rig.c: balloon rescue drawing; collar / bandana and rescue palettes.
   Part of game.c (one translation unit); not compiled on its own. */
/* clipped sprite for the rescue (args in zero page: rq_x, rq_y, q_t, q_a): keeps out of the HUD rows */
void rspr_q(void) {
    if (rq_x < 0 || rq_x > 255 || rq_y < 28 || rq_y > 232) return;
    q_x = rq_x; q_y = rq_y; spr_q();
}
#define rspr(X, Y, T, A) (rq_x = (X), rq_y = (Y), q_t = (T), q_a = (A), rspr_q())
#pragma codesize (push, 100)
void draw_rig_slow(int rx, int ry, unsigned char with_barry) {
    const unsigned char* tl;
    unsigned char n, r, c;
    int bx, by;
    /* basket first so it sits in front of Barry's legs */
    for (c = 0; c < 3; ++c) rspr(rx + (c << 3), ry + 9, spr_basket[c], 3);
    if (with_barry) {
        tl = facing ? barry_idle_left : barry_idle;
        if (powered) rspr(rx + (facing ? BAND_XL : BAND_X), ry + BAND_Y, facing ? barry_band_l[0] : barry_band[0], 1);
        for (r = 0; r < 2; ++r)
            for (c = 0; c < 3; ++c) rspr(rx + (c << 3), ry + (r << 3), tl[r * 3 + c], (r == 1 && c == 1) ? 1 : 0);
    }
    for (r = 0; r < 3; ++r)
        for (c = 0; c < 3; ++c)
            if (rig_str[r * 3 + c]) rspr(rx + (c << 3), ry - 16 + (r << 3), rig_str[r * 3 + c], 0);
    for (n = 0; n < 7; ++n) {
        tl = rb_a[n] == 1 ? spr_bal_r : spr_bal_g;
        bx = rx - 10 + rb_x[n]; by = ry - 64 + rb_y[n];
        if (bx >= 0 && bx <= 239 && by >= 28 && by <= 216) {   /* fully on screen: no clipping per tile */
            q_a = rb_a[n]; q_x = bx; q_y = by; q_t = tl[0]; spr_q();
            q_x += 8; q_t = tl[1]; spr_q();
            q_y += 8; q_t = tl[3]; spr_q();
            q_x -= 8; q_t = tl[2]; spr_q();
        } else {
            rspr(bx, by, tl[0], rb_a[n]); rspr(bx + 8, by, tl[1], rb_a[n]);
            rspr(bx, by + 8, tl[2], rb_a[n]); rspr(bx + 8, by + 8, tl[3], rb_a[n]);
        }
    }
}
#pragma codesize (pop)
/* fast path (rig not near the screen edges): 8-bit x, one visibility test per 8-pixel row */
unsigned char rrow_ok(int yy) {
    if (yy < 28 || yy > 232) return 0;
    q_y = (unsigned char)yy; return 1;
}
#pragma codesize (push, 100)
void draw_rig(int rx, int ry, unsigned char with_barry) {
    static const unsigned char* tl;
    static unsigned char x0, n, r, c, rowy[6], rowv[6];
    if (rx < 12 || rx > 208) { draw_rig_slow(rx, ry, with_barry); return; }
    x0 = (unsigned char)rx;
    if (rrow_ok(ry + 9)) { q_a = 3; for (c = 0; c < 3; ++c) { q_x = x0 + (c << 3); q_t = spr_basket[c]; spr_q(); } }
    if (with_barry) {
        tl = facing ? barry_idle_left : barry_idle;
        if (powered && rrow_ok(ry + BAND_Y)) { q_x = x0 + (facing ? BAND_XL : BAND_X); q_t = facing ? barry_band_l[0] : barry_band[0]; q_a = 1; spr_q(); }
        for (r = 0; r < 2; ++r) {
            if (!rrow_ok(ry + (r << 3))) continue;
            for (c = 0; c < 3; ++c) { q_x = x0 + (c << 3); q_t = tl[r * 3 + c]; q_a = (r == 1 && c == 1) ? 1 : 0; spr_q(); }
        }
    }
    q_a = 0;
    for (r = 0; r < 3; ++r) {
        if (!rrow_ok(ry - 16 + (r << 3))) continue;
        for (c = 0; c < 3; ++c) if (rig_str[r * 3 + c]) { q_x = x0 + (c << 3); q_t = rig_str[r * 3 + c]; spr_q(); }
    }
    for (r = 0; r < 6; ++r) { rowv[r] = rrow_ok(ry - 64 + (r << 3)); rowy[r] = q_y; }
    x0 -= 10;
    for (n = 0; n < 7; ++n) {
        tl = rb_a[n] == 1 ? spr_bal_r : spr_bal_g;
        q_a = rb_a[n]; r = rb_y[n] >> 3;
        if (rowv[r]) { q_y = rowy[r]; q_x = x0 + rb_x[n]; q_t = tl[0]; spr_q(); q_x += 8; q_t = tl[1]; spr_q(); }
        ++r;
        if (rowv[r]) { q_y = rowy[r]; q_x = x0 + rb_x[n]; q_t = tl[2]; spr_q(); q_x += 8; q_t = tl[3]; spr_q(); }
    }
}
#pragma codesize (pop)
/* while the rescue is on screen, sprite palettes 1 and 3 turn red -> pink and orange -> gold (balloons like the
   reference image); restored from the level palette afterwards. $3F17 = SP1 colour 3, $3F1F = SP3 colour 3. */
/* SP1 colour 3: red bandana and collar, purple with the duck */
unsigned char band_col(void) { return powered == 2 ? DUCK_BAND_COL : lv_pal[23]; }
void band_pal(void) { vb_begin(0x3F17, 1); vb_byte(band_col()); }
void rescue_pal(unsigned char on) {
    vb_begin(0x3F17, 1); vb_byte(on ? 0x25 : band_col());
    vb_begin(0x3F1F, 1); vb_byte(on ? 0x28 : lv_pal[31]);
}
