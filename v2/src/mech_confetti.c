/* mech_confetti.c: confetti (the bell).
   Part of game.c (one translation unit); not compiled on its own. */
void confetti_burst(unsigned char x, unsigned char y, unsigned char life) {
    for (k = 0; k < MAXCF; ++k) {
        cf_t[k] = (life >> 1) + (k << 1); cf_x[k] = x; cf_y[k] = y;
        cf_vx[k] = cf_vx0[k]; cf_vy[k] = cf_vy0[k];
    }
}
/* each piece moves every other frame (half the pieces per frame, double step) to stay inside the frame budget;
   all pieces are drawn every frame */
#pragma codesize (push, 200)
void confetti_tick(void) {
    static unsigned char n, cx, cy, ph, fl;
    static signed char v;
    ph = frame_cnt & 1;
    fl = (frame_cnt & 8) ? 0x43 : 0x03;
    for (n = 0; n < MAXCF; ++n) {
        if (!cf_t[n]) continue;
        cx = cf_x[n]; cy = cf_y[n];
        if ((n & 1) == ph) {
            if (--cf_t[n] == 0) continue;
            v = cf_vx[n] << 1;
            if (v < 0) { if (cx < (unsigned char)-v) { cf_t[n] = 0; continue; } }
            else if (cx > 247 - v) { cf_t[n] = 0; continue; }
            cx += v;
            v = cf_vy[n] << 1;
            if (v < 0 && cy < 30 + (unsigned char)-v) { cf_vy[n] = 0; v = 0; }
            cy += v;
            if (cy >= 232) { cf_t[n] = 0; continue; }
            if (!((frame_cnt + n) & 6)) {
                if (cf_vy[n] < 1) ++cf_vy[n];                         /* gravity, then a slow fall */
                if (!((frame_cnt + n) & 8) && cf_vx[n]) cf_vx[n] += cf_vx[n] > 0 ? -1 : 1;
            }
            cf_x[n] = cx; cf_y[n] = cy;
        }
        if (cy >= 28) { q_x = cx; q_y = cy; q_t = spr_conf[n & 1]; q_a = (n & 2) ? fl ^ 0x40 : fl; spr_q(); }
    }
}
#pragma codesize (pop)
