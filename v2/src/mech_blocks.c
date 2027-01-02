/* mech_blocks.c: bumped boxes and bricks, eaten carrots, hidden blocks, mailbox burrows.
   Part of game.c (one translation unit); not compiled on its own. */
#pragma codesize (push, 100)
void check_bone(unsigned int x, unsigned int yy) {
    if (tile_at(x, yy) == MT_BONE) { set_tile(x >> 4, (yy >> 4) - 2, MT_SKY); got_bone(); }
}
#pragma codesize (pop)
const unsigned char bk_lift[12] = {3, 5, 7, 8, 8, 8, 7, 6, 4, 3, 1, 0};
/* SP3 colour 2: normally brown, the brick's red while a brick hops past a purple bandana */
void bk_pal(unsigned char c) { vb_begin(0x3F1E, 1); vb_byte(c); }
void bk_done(void) { set_tile(bk_col, bk_row, bk_tile); bk_t = 0; bk_pal(lv_pal[30]); }
void bk_start(unsigned char col, unsigned char row) {
    if (vbuf_len > 30) return;                     /* no room to redraw it: keep it still */
    bk_col = col; bk_row = row; bk_tile = get_tile(col, row); bk_t = 1;
    if (powered == 2 && bk_tile != MT_USED) bk_pal(0x16);
    set_tile(col, row, MT_GAP);
}
/* every frame: move the hopping block, then put it back */
void bk_step(void) {
    static int sx;
    static unsigned char sy;
    if (!bk_t) return;
    if (bk_t > 12) {
        if (vbuf_len > 30) return;
        bk_done();
        return;
    }
    sx = (int)((unsigned int)bk_col << 4) - (int)cam_x;
    sy = ((bk_row + 2) << 4) - bk_lift[bk_t - 1];
    if (bk_tile == MT_USED) draw_meta(sx, sy, spr_bk_used, 2, 3);
    else if (powered != 2) draw_meta(sx, sy, spr_bk_brick, 2, 1);
    else {   /* the red of SP1 is purple now (his bandana) */
        draw_meta(sx, sy, spr_bk_brick2, 2, 3);
        draw_meta(sx, sy, spr_bk_white, 2, 0);
    }
    ++bk_t;
}
#pragma codesize (push, 100)
void bump(unsigned char col, unsigned char row, unsigned char tt) {
    static unsigned char n;
    static unsigned int x;
    x = (unsigned int)col << 4;
    if (bk_t) bk_done();
    if (tt == MT_BRICK) sfx(SFX_BUMP);
    else if (tt == MT_BOXB) {
        set_tile(col, row, MT_USED);
        spawn_obj(O_BONEPOP, x, (row + 1) << 4);
        got_bone();
    } else if (tt == MT_MULTI) {                   /* the carrot brick: eight hits */
        if (!--multi_n) set_tile(col, row, MT_USED);
        spawn_obj(O_BONEPOP, x, (row + 1) << 4);
        got_bone();
    } else if (tt == MT_HIDGOLD) {                 /* golden carrot: an extra life */
        set_tile(col, row, MT_USED);
        spawn_obj(O_GOLD, x, (row + 2) << 4);
        ++lives; sfx(SFX_ONEUP);
    } else if (tt == MT_BOXT) {
        set_tile(col, row, MT_USED);
        spawn_obj(powered ? O_DUCK : O_TREAT, x, (row + 2) << 4);
        sfx(SFX_POWER);
    } else if (tt == MT_BALLB) {
        set_tile(col, row, MT_USED);
        spawn_obj(O_TOMATO, x, (row + 2) << 4);
        vb_begin(0x3F17, 1); vb_byte(lv_pal[23]);
        sfx(SFX_POWER);
    } else sfx(SFX_BUMP);
    n = get_tile(col, row);
    if (n == MT_BRICK || n == MT_USED || n == MT_MULTI) bk_start(col, row);
    /* knock out enemies standing on the bumped block */
    for (n = 0; n < MAXO; ++n) {
        if (o_t[n] && o_t[n] <= O_ENEMY && o_s[n] == 0 &&
            (o_x[n] + 8) >> 4 == col && o_y[n] + 16 == (row + 2) << 4) { kill_obj(n); add_score(3, 1); }
    }
}
#pragma codesize (pop)
unsigned char is_hidden(unsigned char tt) { return tt == MT_HIDGOLD; }
unsigned char is_box(unsigned char tt) { return tt >= MT_BOXB && tt <= MT_BALLB && tt != MT_USED && tt != MT_HIDDEN; }
/* standing on a mailbox that leads somewhere and pressing DOWN */
void try_burrow(void) {
    static unsigned char c, n;
    static const unsigned char* b;
    if (y >= 192) return;                          /* on the ground, not on a mailbox */
    c = (ux + 12) >> 4;
    for (n = 0, b = lv_bur; n < n_bur; ++n, b += 4) {
        if (c == b[0] || c == b[0] + 1) {
            b_type = b[1]; b_dest = b[2]; b_col = b[3];
            pstate = 5; ptimer = 0; vx = 0; vy = 0; sfx(SFX_FALL);
            return;
        }
    }
}
