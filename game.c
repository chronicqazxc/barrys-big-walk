/* Barry's Big Walk - an NES platformer starring Barry the Jack Russell.
   Build: see build.sh (cc65).  NROM-256, vertical mirroring, horizontal scrolling. */
#pragma static-locals (on)
#include "build/assets.h"

#define PPUCTRL   (*(volatile unsigned char*)0x2000)
#define PPUMASK   (*(volatile unsigned char*)0x2001)
#define PPUSTATUS (*(volatile unsigned char*)0x2002)
#define PPUADDR   (*(volatile unsigned char*)0x2006)
#define PPUDATA   (*(volatile unsigned char*)0x2007)
#define APU(r)    (*(volatile unsigned char*)(0x4000 + (r)))
#define OAM       ((unsigned char*)0x0200)

#define PAD_A 0x80
#define PAD_B 0x40
#define PAD_SELECT 0x20
#define PAD_START 0x10
#define PAD_UP 0x08
#define PAD_DOWN 0x04
#define PAD_LEFT 0x02
#define PAD_RIGHT 0x01

extern unsigned char nmi_wait, nmi_ctrl, nmi_mask, nmi_split, scroll_lo, scroll_hi, frame_cnt;
extern unsigned char col_pending, col_addr_hi, col_addr_lo, attr_addr_hi, attr_addr_lo, vbuf_len;
extern unsigned char col_buf[52], attr_buf[7], vbuf[64];
void __fastcall__ wait_frame(void);
unsigned char __fastcall__ pad_poll(void);

#define SOLID(t) (mt_solid[t])

/* ------------------------------------------------------------------ level tables */
const unsigned char* const lv_map_tab[3] = { lv0_map, lv1_map, lv2_map };
const unsigned char* const lv_obj_tab[3] = { lv0_obj, lv1_obj, lv2_obj };
const unsigned char* const lv_pal_tab[3] = { lv0_pal, lv1_pal, lv2_pal };
const char* const lv_name_tab[3] = { lv0_name, lv1_name, lv2_name };
const unsigned char lv_w_tab[3] = { LV0_W, LV1_W, LV2_W };
const unsigned char lv_goal_tab[3] = { LV0_GOAL, LV1_GOAL, LV2_GOAL };
const unsigned char lv_check_tab[3] = { LV0_CHECK, LV1_CHECK, LV2_CHECK };
const unsigned char crow_wave[32] = { 8,10,11,13,14,15,16,16,16,16,15,14,13,11,10,8,
                                      8,6,5,3,2,1,0,0,0,0,1,2,3,5,6,8 };

/* ------------------------------------------------------------------ state */
#pragma bss-name (push, "ZEROPAGE")
unsigned char pad, pad_old, pad_new, oam_i;
unsigned char i, k, t;
unsigned char q_x, q_y, q_t, q_a, q_c, q_r;
unsigned int q_px, q_py;
unsigned int cam_x;
unsigned int ux;
int py, y;
signed char vx, vy;
int rq_x, rq_y;
#pragma bss-name (pop)

/* powered: 0 = plain Barry (run only), 1 = red bandana (absorbs a hit), 2 = squeaky rubber duck: purple bandana (B barks) */
#define DUCK_BAND_COL 0x13   /* purple; it is SP1 colour 3, shared with the collar, so both turn purple */
unsigned char next_col, cur_lv, lives, bones, powered, start_col;
/* cheat: entered on the title screen (UP UP DOWN DOWN LEFT RIGHT LEFT RIGHT B A); Barry starts with the duck (powered 2)
   and every balloon rescue (hit while plain, pit, timer) gives the duck back. Stays on until power-off/reset. */
#define CHEAT_LEN 10
unsigned char cheat, cheat_i;
const unsigned char cheat_seq[CHEAT_LEN] = { PAD_UP, PAD_UP, PAD_DOWN, PAD_DOWN, PAD_LEFT, PAD_RIGHT, PAD_LEFT, PAD_RIGHT, PAD_B, PAD_A };
unsigned char score[6];
unsigned int timer;
unsigned char time_tick, hud_dirty;
const unsigned char* lv_rows[13];
unsigned char lv_w, lv_goal, lv_check;
const unsigned char* lv_obj;
unsigned char obj_next;
#define MAXMOD 64
unsigned char mod_n, mod_c[MAXMOD], mod_r[MAXMOD], mod_v[MAXMOD];
unsigned int px;
unsigned char on_ground, facing, anim, inv, bark_cd, pstate, ptimer;
/* hit reaction: ouch = frames left of the knockback hop (no control, hurt frame, dizzy stars);
   dazed = the hit costs a life, so the balloons come once he lands (he waits with the stars);
   falling = he dropped below the ground line into a pit (hurt frame + 'aaah'). */
unsigned char ouch, dazed, falling;
unsigned char build_half;
/* balloon rescue: pstate 3 = caught after a fall and carried up, 4 = lowered back at the restart point.
   rig = balloons + strings + basket, drawn at screen position (rig_x, rig_y) = Barry's top-left. */
int rig_x, rig_y;
unsigned char rig_phase, rig_burst;
#define MAXCF 12
unsigned char cf_t[MAXCF], cf_x[MAXCF], cf_y[MAXCF];      /* screen pixels */
signed char cf_vx[MAXCF], cf_vy[MAXCF];                    /* pixels per frame */
const signed char cf_vx0[MAXCF] = { -3, -2, -1, -1, 1, 1, 2, 3, -2, 2, 0, 0 };
const signed char cf_vy0[MAXCF] = { -5, -6, -7, -6, -6, -7, -6, -5, -4, -4, -8, -7 };
/* 16x16 balloons of the rig, front (bottom row) first: offsets from (rig_x - 10, rig_y - 64); 1 = pink, 3 = gold.
   Rows are 16 px apart so no scanline holds more than 6 balloon sprites; 14 px apart sideways so they overlap. */
const unsigned char rb_x[7] = { 7, 21, 0, 14, 28, 7, 21 };
const unsigned char rb_y[7] = { 32, 32, 16, 16, 16, 0, 0 };
const unsigned char rb_a[7] = { 1, 3, 3, 1, 3, 1, 3 };
unsigned char loop_cnt;  /* debug: game loop iterations (lag check in tests) */

#define MAXO 8
#define O_VAC 1
#define O_CROW 2
#define O_HEDGE 3
#define O_BONEPOP 4
#define O_TREAT 5
#define O_BARK 6
#define O_DUCK 7   /* squeaky rubber duck power-up: 2nd box after the bandana, gives the bark wave */
unsigned char o_t[MAXO], o_s[MAXO], o_tm[MAXO], o_y[MAXO], o_base[MAXO];
unsigned int o_x[MAXO];
signed char o_vx[MAXO], o_vy[MAXO];

/* ------------------------------------------------------------------ sound */
const unsigned char *mp_p, *mp_t, *mp_p0, *mp_t0, *sp_p, *sn_p;
unsigned char mt_p, mt_tri, mvol, menv, mus_paused, sp_hi;

void apu_init(void) {
    APU(0x15) = 0x0F; APU(0x17) = 0x40;
    APU(0x01) = 0x08; APU(0x05) = 0x08;
    APU(0x00) = 0x30; APU(0x04) = 0x30; APU(0x08) = 0x80; APU(0x0C) = 0x30;
}
void music_play(const unsigned char* p, const unsigned char* tr) {
    mp_p = mp_p0 = p; mp_t = mp_t0 = tr; mt_p = 1; mt_tri = 1; mus_paused = 0;
}
void music_stop(void) {
    mp_p = 0; mp_t = 0; APU(0x04) = 0x30; APU(0x08) = 0x80;
}
void music_tick(void) {
    unsigned char d;
    if (mus_paused) return;
    if (mp_p) {
        if (--mt_p == 0) {
            d = mp_p[0];
            if (d == 0xFF) { mp_p = mp_p0; d = mp_p[0]; }
            if (d == 0) { mp_p = 0; APU(0x04) = 0x30; }
            else {
                mt_p = d;
                if (mp_p[2] & 0x80) { mvol = 0; APU(0x04) = 0x30; }
                else {
                    mvol = 9; menv = 0;
                    APU(0x04) = 0x70 | mvol; APU(0x06) = mp_p[1]; APU(0x07) = mp_p[2] | 0xF8;
                }
                mp_p += 3;
            }
        } else if (mvol > 3) {
            if (++menv == 3) { menv = 0; --mvol; APU(0x04) = 0x70 | mvol; }
        }
    }
    if (mp_t) {
        if (--mt_tri == 0) {
            d = mp_t[0];
            if (d == 0xFF) { mp_t = mp_t0; d = mp_t[0]; }
            if (d == 0) { mp_t = 0; APU(0x08) = 0x80; }
            else {
                mt_tri = d;
                if (mp_t[2] & 0x80) APU(0x08) = 0x80;
                else { APU(0x08) = 0xFF; APU(0x0A) = mp_t[1]; APU(0x0B) = mp_t[2] | 0xF8; }
                mp_t += 3;
            }
        } else if (mt_tri == 2) APU(0x08) = 0x80;
    }
}
void sfx(unsigned char id) { sp_p = sfx_ptab[id]; sn_p = sfx_ntab[id]; sp_hi = 0xFF; }
void sfx_tick(void) {
    unsigned char v;
    if (sp_p) {
        v = sp_p[0];
        if (v == 0xFF) { sp_p = 0; APU(0x00) = 0x30; }
        else {
            APU(0x00) = 0xB0 | v; APU(0x02) = sp_p[1];
            if (sp_p[2] != sp_hi) { sp_hi = sp_p[2]; APU(0x03) = sp_hi | 0xF8; }
            sp_p += 3;
        }
    }
    if (sn_p) {
        v = sn_p[0];
        if (v == 0xFF) { sn_p = 0; APU(0x0C) = 0x30; }
        else { APU(0x0C) = 0x30 | v; APU(0x0E) = sn_p[1]; APU(0x0F) = 0xF8; sn_p += 2; }
    }
}

/* ------------------------------------------------------------------ PPU helpers */
void frame(void) {
    music_tick(); sfx_tick();
    wait_frame();
    pad_old = pad; pad = pad_poll(); pad_new = pad & (pad ^ pad_old);
}
void ppu_off(void) { nmi_mask = 0; nmi_split = 0; wait_frame(); PPUCTRL = 0; }
void ppu_on(void) { t = PPUSTATUS; PPUCTRL = nmi_ctrl; nmi_mask = 0x1E; frame(); }
void vram_adr(unsigned int a) { PPUADDR = a >> 8; PPUADDR = (unsigned char)a; }
void clear_nt(void) {
    unsigned int n;
    vram_adr(0x2000);
    for (n = 0; n < 0x800; ++n) PPUDATA = 0;
}
void load_pal(const unsigned char* p) {
    vram_adr(0x3F00);
    for (k = 0; k < 32; ++k) PPUDATA = p[k];
    vram_adr(0);
}
void put_str(unsigned int adr, const char* s) {
    vram_adr(adr);
    while (*s) PPUDATA = *s++;
}
void hide_sprites(void) { k = 0; do { OAM[k] = 0xF0; k += 4; } while (k); }
void wait_frames(unsigned char n) { while (n--) frame(); }
void vb_begin(unsigned int adr, unsigned char len) {
    vbuf[vbuf_len++] = adr >> 8; vbuf[vbuf_len++] = (unsigned char)adr; vbuf[vbuf_len++] = len;
}
void vb_byte(unsigned char b) { vbuf[vbuf_len++] = b; }

/* ------------------------------------------------------------------ sprites */
/* hot helpers take their arguments in zero-page globals (cc65 stack arguments are slow) */
void spr_q(void) {
    if (oam_i == 0) return;
    OAM[oam_i] = q_y - 1; OAM[oam_i + 1] = q_t; OAM[oam_i + 2] = q_a; OAM[oam_i + 3] = q_x;
    oam_i += 4;
}
#define spr(X, Y, T, A) (q_x = (X), q_y = (Y), q_t = (T), q_a = (A), spr_q())
void finish_oam(void) { while (oam_i) { OAM[oam_i] = 0xF0; oam_i += 4; } }
/* 16 pixel wide metasprite, h = 1 or 2 tile rows; attr bit6 = h-flip, bit7 = v-flip */
void draw_meta(int sx, unsigned char sy, const unsigned char* tl, unsigned char rows, unsigned char attr) {
    unsigned char a, b, c, d;
    if (sx < -15 || sx > 255 || sy >= 240) return;
    if (attr & 0x40) { a = tl[1]; b = tl[0]; } else { a = tl[0]; b = tl[1]; }
    if (rows == 2) {
        if (attr & 0x40) { c = tl[3]; d = tl[2]; } else { c = tl[2]; d = tl[3]; }
        if (attr & 0x80) { t = a; a = c; c = t; t = b; b = d; d = t; }
    }
    q_a = attr;
    if (sx >= 0) { q_x = sx; q_y = sy; q_t = a; spr_q(); if (rows == 2) { q_y = sy + 8; q_t = c; spr_q(); } }
    if (sx + 8 <= 255) { q_x = sx + 8; q_y = sy; q_t = b; spr_q(); if (rows == 2) { q_y = sy + 8; q_t = d; spr_q(); } }
}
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
        if (sx + dx >= 0 && sx + dx <= 255) spr(sx + dx, sy + BAND_Y, face ? barry_band_l[f] : barry_band[f], 1);
    }
    for (row = 0; row < 2; ++row) {
        for (col = 0; col < 3; ++col) {
            tile = tl[row * 3 + col]; attr = 0;
            if (row == 1 && col == 1) attr = 1;
            dx = col << 3;
            if (sx + dx >= 0 && sx + dx <= 255) spr(sx + dx, sy + (row << 3), tile, attr);
        }
    }
}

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

/* clipped sprite for the rescue (args in zero page: rq_x, rq_y, q_t, q_a): keeps out of the HUD rows */
void rspr_q(void) {
    if (rq_x < 0 || rq_x > 255 || rq_y < 28 || rq_y > 232) return;
    q_x = rq_x; q_y = rq_y; spr_q();
}
#define rspr(X, Y, T, A) (rq_x = (X), rq_y = (Y), q_t = (T), q_a = (A), rspr_q())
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
/* fast path (rig not near the screen edges): 8-bit x, one visibility test per 8-pixel row */
unsigned char rrow_ok(int yy) {
    if (yy < 28 || yy > 232) return 0;
    q_y = (unsigned char)yy; return 1;
}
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
/* while the rescue is on screen, sprite palettes 1 and 3 turn red -> pink and orange -> gold (balloons like the
   reference image); restored from the level palette afterwards. $3F17 = SP1 colour 3, $3F1F = SP3 colour 3. */
/* SP1 colour 3: red bandana and collar, purple with the duck */
unsigned char band_col(void) { return powered == 2 ? DUCK_BAND_COL : lv_pal_tab[cur_lv][23]; }
void band_pal(void) { vb_begin(0x3F17, 1); vb_byte(band_col()); }
void rescue_pal(unsigned char on) {
    vb_begin(0x3F17, 1); vb_byte(on ? 0x25 : band_col());
    vb_begin(0x3F1F, 1); vb_byte(on ? 0x28 : lv_pal_tab[cur_lv][31]);
}
void confetti_burst(unsigned char x, unsigned char y, unsigned char life) {
    for (k = 0; k < MAXCF; ++k) {
        cf_t[k] = (life >> 1) + (k << 1); cf_x[k] = x; cf_y[k] = y;
        cf_vx[k] = cf_vx0[k]; cf_vy[k] = cf_vy0[k];
    }
}
/* each piece moves every other frame (half the pieces per frame, double step) to stay inside the frame budget;
   all pieces are drawn every frame */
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

/* ------------------------------------------------------------------ level map */
unsigned char get_tile_q(void) {   /* q_c, q_r */
    t = lv_rows[q_r][q_c];
    if (t == MT_BOXB || t == MT_BOXT || t == MT_BONE) {
        for (k = 0; k < mod_n; ++k) if (mod_c[k] == q_c && mod_r[k] == q_r) return mod_v[k];
    }
    return t;
}
#define get_tile(C, R) (q_c = (C), q_r = (R), get_tile_q())
unsigned char tile_q(void) {        /* q_px, q_py (world pixels) */
    if (q_py < 32 || q_py >= 240) return MT_SKY;
    q_c = q_px >> 4;
    if (q_c >= lv_w || (q_px >> 8) >= 16) return MT_STONE;
    q_r = ((unsigned char)q_py >> 4) - 2;
    return get_tile_q();
}
#define tile_at(X, Y) (q_px = (X), q_py = (Y), tile_q())
void set_tile(unsigned char c, unsigned char r, unsigned char v) {
    unsigned int adr;
    if (mod_n < MAXMOD) { mod_c[mod_n] = c; mod_r[mod_n] = r; mod_v[mod_n] = v; ++mod_n; }
    if (vbuf_len > 50) return;
    adr = ((c & 16) ? 0x2400 : 0x2000) + ((unsigned int)(r + 2) << 6) + ((c & 15) << 1);
    vb_begin(adr, 2); vb_byte(mt_tl[v]); vb_byte(mt_tr[v]);
    vb_begin(adr + 32, 2); vb_byte(mt_bl[v]); vb_byte(mt_br[v]);
}
unsigned char pal_a[14], pal_b[14];
const unsigned char* lv_map;
/* column streaming is split in two halves (tiles, then attributes) to stay inside one frame each */
void build_col_tiles(unsigned char col) {
    static const unsigned char* bp;
    static unsigned char r, m, j;
    col_addr_hi = (col & 16) ? 0x24 : 0x20; col_addr_lo = 0x80 + ((col & 15) << 1);
    bp = lv_map + col;
    for (r = 0, j = 0; r < 13; ++r, j += 2) {
        m = *bp;
        if (m == MT_BOXB || m == MT_BOXT || m == MT_BONE) m = get_tile(col, r);
        col_buf[j] = mt_tl[m]; col_buf[j + 1] = mt_bl[m];
        col_buf[26 + j] = mt_tr[m]; col_buf[27 + j] = mt_br[m];
        bp += lv_w;
    }
}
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
void build_col(unsigned char col) { build_col_tiles(col); build_col_attr(col); }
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

/* ------------------------------------------------------------------ HUD / score */
void add_score(unsigned char pos, unsigned char n) {
    score[pos] += n;
    for (; pos; --pos) { while (score[pos] > 9) { score[pos] -= 10; ++score[pos - 1]; } }
    if (score[0] > 9) score[0] = 9;
    hud_dirty |= 1;
}
void hud_update(void) {
    if ((hud_dirty & 1) && vbuf_len < 48) {
        vb_begin(0x2043, 6); for (k = 0; k < 6; ++k) vb_byte('0' + score[k]); hud_dirty &= ~1;
    }
    if ((hud_dirty & 2) && vbuf_len < 56) {
        vb_begin(0x204D, 2); vb_byte('0' + bones / 10); vb_byte('0' + bones % 10); hud_dirty &= ~2;
    }
    if ((hud_dirty & 4) && vbuf_len < 54) {
        vb_begin(0x205B, 3);
        vb_byte('0' + timer / 100); vb_byte('0' + (timer / 10) % 10); vb_byte('0' + timer % 10);
        hud_dirty &= ~4;
    }
}
void got_bone(void) {
    add_score(4, 1);
    if (++bones >= 100) { bones = 0; ++lives; sfx(SFX_ONEUP); } else sfx(SFX_BONE);
    hud_dirty |= 2;
}

/* ------------------------------------------------------------------ objects */
unsigned char spawn_obj(unsigned char type, unsigned int x, unsigned char yy) {
    for (k = 0; k < MAXO; ++k) {
        if (!o_t[k]) {
            o_t[k] = type; o_x[k] = x; o_y[k] = yy; o_base[k] = yy;
            o_vx[k] = -1; o_vy[k] = 0; o_s[k] = 0; o_tm[k] = 0;
            return k;
        }
    }
    return 0xFF;
}
void spawn_due(void) {
    unsigned char c = (cam_x >> 4) + 17;
    while (lv_obj[obj_next * 3] != 255 && lv_obj[obj_next * 3] <= c) {
        spawn_obj(lv_obj[obj_next * 3 + 2], (unsigned int)lv_obj[obj_next * 3] << 4,
                  (lv_obj[obj_next * 3 + 1] + 2) << 4);
        ++obj_next;
    }
}
void walker(unsigned char n, unsigned char h) {
    unsigned int ex, front;
    unsigned char bottom;
    if (o_t[n] >= O_TREAT || (frame_cnt & 1)) o_x[n] += o_vx[n];   /* power-up items move every frame */
    ex = o_x[n];
    front = o_vx[n] > 0 ? ex + 15 : ex;
    if (SOLID(tile_at(front, o_y[n] + (h >> 1)))) o_vx[n] = -o_vx[n];
    bottom = o_y[n] + h;
    if (SOLID(tile_at(ex + 8, bottom))) {
        o_y[n] = (bottom & 0xF0) - h; o_vy[n] = 0;
        if (o_t[n] == O_HEDGE && !SOLID(tile_at(o_vx[n] > 0 ? ex + 16 : ex - 1, bottom))) o_vx[n] = -o_vx[n];
    } else {
        if (o_vy[n] < 4) ++o_vy[n];
        o_y[n] += o_vy[n];
    }
}
/* walking pigeon: walks, and every couple of seconds flaps up for a short flight.
   o_base = 0xFF while flying (O_VAC does not use o_base otherwise). */
void pigeon(unsigned char n) {
    unsigned char bottom;
    if (o_base[n] == 0xFF) {
        o_x[n] += o_vx[n];
        if (SOLID(tile_at(o_vx[n] > 0 ? o_x[n] + 15 : o_x[n], o_y[n] + 8))) o_vx[n] = -o_vx[n];
        if ((++o_tm[n] & 7) == 0 && o_vy[n] < 3) ++o_vy[n];
        if (o_vy[n] < 0 && SOLID(tile_at(o_x[n] + 8, o_y[n]))) o_vy[n] = 0;
        o_y[n] += o_vy[n];
        bottom = o_y[n] + 16;
        if (o_vy[n] > 0 && SOLID(tile_at(o_x[n] + 8, bottom))) {
            o_y[n] = (bottom & 0xF0) - 16; o_vy[n] = 0; o_base[n] = 0; o_tm[n] = 0;
        }
        return;
    }
    walker(n, 16);
    if (o_vy[n] == 0 && ++o_tm[n] >= 90 + (n << 3)) { o_base[n] = 0xFF; o_vy[n] = -2; o_tm[n] = 0; }
}
void kill_obj(unsigned char n) { o_s[n] = 2; o_vy[n] = -4; o_tm[n] = 0; }
void objects_update(void) {
    unsigned char n, m;
    for (n = 0; n < MAXO; ++n) {
        if (!o_t[n]) continue;
        if (o_x[n] + 48 < cam_x || o_x[n] > cam_x + 320) { o_t[n] = 0; continue; }
        if (o_s[n] == 1) { if (++o_tm[n] > 30) o_t[n] = 0; continue; }
        if (o_s[n] == 2) {
            if (++o_tm[n] & 1) ++o_vy[n];
            o_y[n] += o_vy[n];
            if (o_y[n] >= 232 && o_vy[n] > 0) o_t[n] = 0;
            continue;
        }
        switch (o_t[n]) {
        case O_VAC: pigeon(n); break;
        case O_HEDGE: walker(n, 16); break;
        case O_TREAT: if (o_tm[n] < 16) { ++o_tm[n]; --o_y[n]; o_vx[n] = 1; } else walker(n, 8); break;
        case O_DUCK:                            /* rises out of the box, hops, then slides like the bandana */
            if (o_tm[n] < 16) { ++o_tm[n]; --o_y[n]; o_vx[n] = 1; if (o_tm[n] == 16) o_vy[n] = -5; }
            else if (o_vy[n] < 0) { o_y[n] += o_vy[n]; o_x[n] += o_vx[n]; if (++o_tm[n] & 1) ++o_vy[n]; }
            else walker(n, 16);   /* 16x16 duck */
            break;
        case O_CROW:
            --o_x[n];
            o_y[n] = o_base[n] - 8 + crow_wave[(o_tm[n] >> 1) & 31];
            ++o_tm[n];
            break;
        case O_BONEPOP:
            o_y[n] -= 3; if (++o_tm[n] > 10) o_t[n] = 0; break;
        case O_BARK:
            o_x[n] += o_vx[n];
            if (++o_tm[n] > 18) { o_t[n] = 0; break; }
            for (m = 0; m < MAXO; ++m) {
                if (o_t[m] >= O_VAC && o_t[m] <= O_HEDGE && o_s[m] == 0 &&
                    o_x[n] + 14 >= o_x[m] && o_x[n] <= o_x[m] + 14 &&
                    o_y[n] + 14 >= o_y[m] + 2 && o_y[n] <= o_y[m] + 14) {
                    kill_obj(m); o_t[n] = 0; add_score(3, 2); sfx(SFX_STOMP); break;
                }
            }
            break;
        }
        if (o_y[n] >= 232 && o_t[n] != O_BONEPOP && o_vy[n] >= 0) o_t[n] = 0;
    }
}
void objects_draw(void) {
    unsigned char n, fl;
    int sx;
    for (n = 0; n < MAXO; ++n) {
        if (!o_t[n]) continue;
        sx = (int)o_x[n] - (int)cam_x;
        fl = (o_s[n] == 2) ? 0x80 : 0;
        switch (o_t[n]) {
        case O_VAC:
            if (o_s[n] == 1) draw_meta(sx, o_y[n], spr_vacsq, 2, 2 | (o_vx[n] > 0 ? 0x40 : 0));
            else if (o_base[n] == 0xFF) draw_meta(sx, o_y[n], (frame_cnt & 4) ? spr_crow1 : spr_crow2, 2, 2 | fl | (o_vx[n] > 0 ? 0x40 : 0));
            else draw_meta(sx, o_y[n], (frame_cnt & 8) ? spr_vac1 : spr_vac2, 2, 2 | fl | (o_vx[n] > 0 ? 0x40 : 0));
            break;
        case O_HEDGE:
            draw_meta(sx, o_y[n], (frame_cnt & 16) ? spr_hedge1 : spr_hedge2, 2, 3 | fl | (o_vx[n] > 0 ? 0x40 : 0));
            break;
        case O_CROW:
            draw_meta(sx, o_y[n], (frame_cnt & 8) ? spr_crow1 : spr_crow2, 2, 2 | fl);
            break;
        case O_BONEPOP: draw_meta(sx, o_y[n] - 8, spr_bone_it, 2, 3); break;   /* carrot 16x16, SP3 orange */
        case O_TREAT: draw_meta(sx, o_y[n], spr_treat_it, 1, 1); break;
        case O_DUCK: draw_meta(sx, o_y[n], spr_duck_it, 2, 3 | (o_vx[n] < 0 ? 0x40 : 0)); break;
        case O_BARK: draw_meta(sx, o_y[n], spr_bark_spr, 2, 1 | (o_vx[n] < 0 ? 0x40 : 0)); break;
        }
    }
}

/* ------------------------------------------------------------------ player */
/* Barry never dies: every hit, a fall or the timer running out calls the balloons (costs a life).
   From a pit the rig rises from below with him (rig_phase 0); anywhere else the empty rig swoops down to
   where he stands (rig_phase 3) and then carries him up. */
void rescue(void) {
    if (pstate) return;
    pstate = 3; ptimer = 0; vx = 0; vy = 0; rig_burst = 0;
    rig_x = (int)(px >> 4) - (int)cam_x;
    ouch = 0;
    music_play(mus_rescue_p, mus_rescue_t); rescue_pal(1);
    if (py >= (228 << 4)) { rig_y = 228; rig_phase = 0; dazed = 0; }      /* the 'aaah' keeps playing */
    else { rig_y = -24; rig_phase = 3; if (!dazed) sfx(SFX_HURT); }
}
/* knock_left: 1 = the enemy is on his right, so he is knocked to the left */
void hurt(unsigned char knock_left) {
    if (inv || pstate || ouch) return;
    /* knockback hop away from the enemy, facing it; no control until he lands */
    vx = knock_left ? -20 : 20; facing = knock_left ? 0 : 1;
    vy = -44; on_ground = 0; ouch = 22; sfx(SFX_YELP);
    if (powered) { --powered; inv = 100; band_pal(); }   /* duck -> bandana -> plain */
    else dazed = 1;                                   /* the balloons come once he has landed */
}
void check_bone(unsigned int x, unsigned int yy) {
    if (tile_at(x, yy) == MT_BONE) { set_tile(x >> 4, (yy >> 4) - 2, MT_SKY); got_bone(); }
}
void bump(unsigned char col, unsigned char row, unsigned char tt) {
    unsigned char n;
    if (tt == MT_BOXB) {
        set_tile(col, row, MT_USED);
        spawn_obj(O_BONEPOP, (unsigned int)col << 4, (row + 1) << 4);
        got_bone();
    } else if (tt == MT_BOXT) {
        set_tile(col, row, MT_USED);
        spawn_obj(powered ? O_DUCK : O_TREAT, (unsigned int)col << 4, ((row + 2) << 4));   /* like Mario: 2nd power-up */
        sfx(SFX_POWER);
    } else sfx(SFX_BUMP);
    /* knock out enemies standing on the bumped block */
    for (n = 0; n < MAXO; ++n) {
        if (o_t[n] >= O_VAC && o_t[n] <= O_HEDGE && o_s[n] == 0 &&
            (o_x[n] + 8) >> 4 == col && o_y[n] + 16 == (row + 2) << 4) { kill_obj(n); add_score(3, 1); }
    }
}
void player_update(void) {
    unsigned char maxv, t1, col, row;
    unsigned int cx;
    maxv = (pad & PAD_B) ? 30 : 18;
    if (pad & PAD_LEFT) { facing = 1; if (vx > -(signed char)maxv) vx -= (vx > 0) ? 4 : 2; }
    else if (pad & PAD_RIGHT) { facing = 0; if (vx < (signed char)maxv) vx += (vx < 0) ? 4 : 2; }
    else if (on_ground) {
        if (vx > 0) { vx -= 2; if (vx < 0) vx = 0; }
        else if (vx < 0) { vx += 2; if (vx > 0) vx = 0; }
    }
    if (vx > (signed char)maxv) --vx;
    if (vx < -(signed char)maxv) ++vx;
    if ((pad_new & PAD_A) && on_ground) {
        vy = (vx > 22 || vx < -22) ? -84 : -76; on_ground = 0; sfx(SFX_JUMP);
    }
    if (vy < 0 && (pad & PAD_A)) vy += 3; else vy += 6;
    if (vy > 64) vy = 64;
    if (bark_cd) --bark_cd;
    if ((pad_new & PAD_B) && !bark_cd && powered == 2) {   /* bark wave only with the duck */
        k = spawn_obj(O_BARK, facing ? (px >> 4) - 10 : (px >> 4) + 18, (py >> 4));
        if (k != 0xFF) { o_vx[k] = facing ? -4 : 4; bark_cd = 24; sfx(SFX_BARK); }
    }
    if (inv) --inv;

    /* horizontal */
    if (vx < 0 && px < (unsigned int)(-vx)) px = 0; else px += vx;
    ux = px >> 4;
    y = py >> 4;
    if (ux < cam_x) { ux = cam_x; px = ux << 4; vx = 0; }
    if (ux > ((unsigned int)lv_w << 4) - 24) { ux = ((unsigned int)lv_w << 4) - 24; px = ux << 4; vx = 0; }
    if (vx > 0) {
        if (SOLID(tile_at(ux + 19, y + 3)) || SOLID(tile_at(ux + 19, y + 15))) {
            ux = ((ux + 19) & 0xFFF0) - 20; px = ux << 4; vx = 0;
        }
    } else if (vx < 0) {
        if (SOLID(tile_at(ux + 4, y + 3)) || SOLID(tile_at(ux + 4, y + 15))) {
            ux = ((ux + 4) | 15) + 1 - 4; px = ux << 4; vx = 0;
        }
    }
    /* vertical */
    py += vy;
    if (py < 0) { py = 0; vy = 0; }
    y = py >> 4;
    if (vy >= 0) {
        if (SOLID(tile_at(ux + 6, y + 16)) || SOLID(tile_at(ux + 17, y + 16))) {
            y = ((y + 16) & 0xFFF0) - 16; py = y << 4; vy = 0; on_ground = 1;
        } else on_ground = 0;
    } else {
        t1 = tile_at(ux + 7, y + 2);
        if (SOLID(t1) || SOLID(tile_at(ux + 16, y + 2))) {
            cx = ux + 12;
            row = ((y + 2) >> 4) - 2;
            col = cx >> 4;
            t = get_tile(col, row);
            if (!SOLID(t)) { col = SOLID(t1) ? (ux + 7) >> 4 : (ux + 16) >> 4; t = get_tile(col, row); }
            bump(col, row, t);
            y = (((y + 2) | 15) + 1) - 2; py = y << 4; vy = 0;
        }
    }
    /* bones in the air */
    check_bone(ux + 8, y + 6); check_bone(ux + 16, y + 6); check_bone(ux + 12, y + 13);
    if (on_ground && vx) { if (++anim > 40) anim = 0; } else anim = 0;
    if (y >= 196 && !on_ground && vy > 0 && !falling) { falling = 1; ouch = 0; sfx(SFX_FALL); }   /* below the ground line: in a pit */
    if (y >= 236) { rescue(); return; }   /* fell into a pit (seen falling a little longer): the balloons catch him */
    if ((ux >> 4) >= lv_check && start_col < lv_check) start_col = lv_check;
    if (ux + 12 >= ((unsigned int)lv_goal << 4) + 12 && on_ground) {
        pstate = 2; ptimer = 0; vx = 0; music_play(mus_clear_p, mus_clear_t);
    }
}
void collide_objects(void) {
    unsigned char n, pt, pb;
    unsigned int pl, pr;
    pl = ux + 4; pr = ux + 19; pt = y + 2; pb = y + 15;
    for (n = 0; n < MAXO; ++n) {
        if (!o_t[n] || o_s[n]) continue;
        if (o_t[n] <= O_HEDGE) {
            if (pr >= o_x[n] + 2 && pl <= o_x[n] + 13 && pb >= o_y[n] + 5 && pt <= o_y[n] + 15) {
                if (o_t[n] != O_HEDGE && vy > 0 && pb < o_y[n] + 12) {
                    if (o_t[n] == O_VAC && o_base[n] != 0xFF) { o_s[n] = 1; o_tm[n] = 0; } else kill_obj(n);
                    vy = (pad & PAD_A) ? -72 : -48;
                    add_score(3, 1); sfx(SFX_STOMP);
                } else hurt(o_x[n] + 8 > ux + 12);
            }
        } else if (o_t[n] == O_TREAT || o_t[n] == O_DUCK) {
            if (pr >= o_x[n] && pl <= o_x[n] + 15 && pb >= o_y[n] && pt <= o_y[n] + (o_t[n] == O_DUCK ? 15 : 7)) {
                if (o_t[n] == O_DUCK) { powered = 2; band_pal(); } else if (!powered) powered = 1;
                o_t[n] = 0; add_score(2, 1); sfx(SFX_ONEUP);
            }
        }
    }
}
void draw_player(void) {
    int sx;
    unsigned char f;
    if (pstate == 2 && ptimer > 0) return;           /* he went into his house */
    if (pstate >= 3) return;                          /* in the rescue basket (drawn by draw_rig) */
    if (py < 0 || (py >> 4) >= 240) return;
    if (inv && (frame_cnt & 2)) return;
    sx = (int)(px >> 4) - (int)cam_x;
    if (!on_ground) f = 3;
    else if (vx) f = anim < 10 ? 1 : anim < 20 ? 0 : anim < 30 ? 2 : 0;
    else f = 0;
    if (pstate == 0 && bark_cd > 12) f = 4;          /* bark frame for the first 12 frames after B */
    if (ouch || falling) f = 5;                       /* hurt: ear up, eyes squeezed, yelping */
    if (ouch || dazed) draw_stars(sx, py >> 4);
    draw_barry_at(sx, py >> 4, f, facing, powered);
}

/* ------------------------------------------------------------------ screens */
void draw_hud_static(void) {
    unsigned char c;
    put_str(0x2023, "BARRY"); put_str(0x202B, "CARROT"); put_str(0x2032, "WORLD"); put_str(0x203A, "TIME");
    vram_adr(0x204B); PPUDATA = HUDBONE_TILE; PPUDATA = 'x';
    vram_adr(0x2053); PPUDATA = '1'; PPUDATA = '-'; PPUDATA = '1' + cur_lv;
    vram_adr(0x2060 + 30); PPUDATA = HUDDOT_TILE;
    vram_adr(0x23C0); for (c = 0; c < 8; ++c) PPUDATA = (c == 2) ? 0x15 : 0x55;   /* carrot icon (col 11, row 2) uses pal 0 */
}
void load_level(void) {
    unsigned char c, cam_col;
    const unsigned char* map;
    ppu_off();
    nmi_ctrl = 0x88;
    lv_w = lv_w_tab[cur_lv]; lv_goal = lv_goal_tab[cur_lv]; lv_check = lv_check_tab[cur_lv];
    map = lv_map_tab[cur_lv]; lv_map = map; build_half = 0;
    for (c = 0; c < 13; ++c) lv_rows[c] = map + (unsigned int)c * lv_w;
    lv_obj = lv_obj_tab[cur_lv];
    mod_n = 0; vbuf_len = 0; col_pending = 0;
    for (c = 0; c < MAXO; ++c) o_t[c] = 0;
    cam_col = start_col;
    cam_x = (unsigned int)cam_col << 4;
    px = (cam_x + 40) << 4; py = 192 << 4; vx = 0; vy = 0;
    facing = 0; inv = 0; bark_cd = 0; pstate = 0; ptimer = 0; on_ground = 1; anim = 0; ouch = 0; dazed = 0; falling = 0;
    timer = 300; time_tick = 0; hud_dirty = 7;
    obj_next = 0;
    while (lv_obj[obj_next * 3] != 255 && lv_obj[obj_next * 3] < cam_col + 12) ++obj_next;
    load_pal(lv_pal_tab[cur_lv]);
    vram_adr(0x3F17); PPUDATA = band_col();
    clear_nt();
    draw_hud_static();
    for (c = 0; c < 17; ++c) { build_col(cam_col + c); write_col_direct(); }
    next_col = cam_col + 17;
    hide_sprites();
    OAM[0] = 23; OAM[1] = SPR0_TILE; OAM[2] = 0x20; OAM[3] = 240;
    scroll_lo = cam_x & 0xFF; scroll_hi = (cam_x >> 8) & 1;
    nmi_split = 1;
    ppu_on();
}
void camera_update(void) {
    unsigned int maxc, tgt;
    maxc = ((unsigned int)lv_w << 4) - 256;
    if (ux > cam_x + 112) {
        tgt = ux - 112;
        if (tgt > cam_x + 4) tgt = cam_x + 4;
        cam_x = tgt;
        if (cam_x > maxc) cam_x = maxc;
    }
    if (!col_pending && next_col < lv_w && ((unsigned int)next_col << 4) < cam_x + 288) {
        if (!build_half) { build_col_tiles(next_col); build_half = 1; }
        else { build_col_attr(next_col); build_half = 0; col_pending = 1; ++next_col; }
    }
}
void pause_loop(void) {
    mus_paused = 1; APU(0x04) = 0x30; APU(0x08) = 0x80;
    sfx(SFX_PAUSE);
    do { frame(); } while (!(pad_new & PAD_START));
    mus_paused = 0;
}
/* returns 1 = stage cleared, 2 = rescued by the balloons (costs a life; restart at the checkpoint).
   arrive = 1: the balloons lower Barry to his start position first. */
unsigned char play_level(unsigned char arrive) {
    load_level();
    music_play(mus_main_p, mus_main_t);
    for (k = 0; k < MAXCF; ++k) cf_t[k] = 0;
    if (arrive) { rescue_pal(1); pstate = 4; rig_phase = 0; rig_x = (int)(px >> 4) - (int)cam_x; rig_y = -24; }
    while (1) {
        if ((pad_new & PAD_START) && pstate == 0) pause_loop();
        if (pstate == 0) {
            if (ouch || dazed) { pad = 0; pad_new = 0; }   /* knocked back: no control */
            player_update();
            if (pstate == 0 && (ouch || dazed)) {
                if (ouch > 1) --ouch;
                else if (on_ground) { ouch = 0; if (dazed) rescue(); }
            }
            if (pstate == 0) {
                camera_update();
                spawn_due();
                objects_update();
                if (!ouch && !dazed) collide_objects();
                if (++time_tick >= 24) {
                    time_tick = 0;
                    if (timer) { --timer; hud_dirty |= 4; }
                    if (!timer) rescue();
                }
            }
        } else if (pstate == 3) {                      /* carried up and away */
            if (rig_phase == 3) {                      /* empty rig swoops down to him */
                rig_y += 5;
                if (rig_y >= (py >> 4)) { rig_y = py >> 4; rig_phase = 0; }
            } else if (rig_phase == 0) {
                rig_y -= 2;
                if (!rig_burst && rig_y <= 196) { rig_burst = 1; confetti_burst(rig_x + 8, rig_y + 4, 100); sfx(SFX_POP); }
                if (rig_y <= 100) { rig_phase = 1; ptimer = 0; }
            } else if (rig_phase == 1) {
                if (++ptimer > 30) rig_phase = 2;
            } else {
                rig_y -= 2;
                if (rig_y < -4) return 2;
            }
        } else if (pstate == 4) {                      /* lowered at the restart point */
            if (rig_phase == 0) {
                rig_y += (rig_y < 150) ? 3 : 1;
                if (rig_y >= 192) { rig_y = 192; rig_phase = 1; confetti_burst(rig_x + 8, 196, 40); sfx(SFX_POP); }
            } else {                                   /* he hops out; the empty basket floats away */
                rig_y -= 4;
                if (rig_y < -4) { pstate = 0; inv = 60; on_ground = 1; rescue_pal(0); }
            }
        } else {
            ++ptimer;
            if (ptimer > 60) {
                if (timer) {
                    k = timer > 3 ? 3 : timer; timer -= k;
                    add_score(4, 5 * k); hud_dirty |= 4;
                    if (!(ptimer & 3)) sfx(SFX_TICK);
                    ptimer = 61;
                } else if (ptimer > 150) return 1;
            }
        }
        oam_i = 4;
        draw_player();
        if (pstate == 4 && rig_phase) draw_barry_at(rig_x, 192, 0, facing, powered);
        if (pstate == 3 && rig_phase == 3) {         /* waits for the balloons: dazed after a hit */
            if (dazed) draw_stars(rig_x, py >> 4);
            draw_barry_at(rig_x, py >> 4, dazed ? 5 : 0, facing, powered);
        }
        if (pstate >= 3) draw_rig(rig_x + (crow_wave[(frame_cnt >> 1) & 31] >> 2) - 2, rig_y,
                                  !((pstate == 4 && rig_phase) || (pstate == 3 && rig_phase == 3)));
        objects_draw();
        confetti_tick();
        finish_oam();
        hud_update();
        scroll_lo = cam_x & 0xFF; scroll_hi = (cam_x >> 8) & 1; ++loop_cnt;
        frame();
    }
}
void center_str(unsigned char row, const char* s) {
    unsigned char n = 0;
    while (s[n]) ++n;
    put_str(0x2000 + ((unsigned int)row << 5) + ((32 - n) >> 1), s);
}
void card(void) {
    ppu_off();
    nmi_ctrl = 0x88;
    load_pal(card_pal);
    if (powered == 2) { vram_adr(0x3F17); PPUDATA = DUCK_BAND_COL; }
    clear_nt(); hide_sprites();
    vram_adr(0x2000 + (9 << 5) + 12);
    put_str(0x2000 + (9 << 5) + 12, "WORLD 1-");
    PPUDATA = '1' + cur_lv;
    center_str(11, lv_name_tab[cur_lv]);
    vram_adr(0x2000 + (16 << 5) + 16); PPUDATA = 'x'; PPUDATA = ' ';
    if (lives >= 10) PPUDATA = '0' + lives / 10;
    PPUDATA = '0' + lives % 10;
    if (cur_lv == 0 && start_col == 0) center_str(22, "HELP BARRY WALK HOME!");
    oam_i = 4; draw_barry_at(104, 124, 0, 0, powered); finish_oam();
    scroll_lo = 0; scroll_hi = 0;
    ppu_on();
    wait_frames(150);
}
void portrait_screen(unsigned char top) {
    unsigned char ax, ay, a, q, tc, tr;
    for (tr = 0; tr < PORT_H; ++tr) {
        vram_adr(0x2000 + ((unsigned int)(top + tr) << 5) + 11);
        for (tc = 0; tc < PORT_W; ++tc) PPUDATA = portrait[tr * PORT_W + tc];
    }
    vram_adr(0x23C0);
    for (ay = 0; ay < 8; ++ay) {
        for (ax = 0; ax < 8; ++ax) {
            a = 0;
            for (q = 0; q < 4; ++q) {
                tc = (ax << 2) + ((q & 1) << 1); tr = (ay << 2) + ((q & 2));
                if (!(tc >= 10 && tc <= 20 && tr >= top && tr < top + PORT_H)) a |= 1 << (q << 1);
            }
            PPUDATA = a;
        }
    }
}
void title(void) {
    unsigned char blink = 0;
    ppu_off();
    nmi_ctrl = 0x98;
    load_pal(title_pal); clear_nt(); hide_sprites();
    center_str(2, "BARRY'S BIG WALK");
    portrait_screen(6);
    center_str(18, "PUSH START");
    center_str(21, "A  JUMP");
    center_str(22, "B  RUN / DUCK: BARK");
    center_str(25, "STARRING BARRY");
    center_str(26, "THE JACK RUSSELL TERRIER");
    if (cheat) center_str(19, "CHEAT ON");
    scroll_lo = 0; scroll_hi = 0;
    ppu_on();
    music_play(mus_main_p, mus_main_t);
    cheat_i = 0;
    while (1) {
        frame();
        if (pad_new & PAD_START) break;
        if (pad_new && !cheat) {                 /* cheat code: a wrong button restarts the sequence */
            if (pad_new == cheat_seq[cheat_i]) ++cheat_i;
            else if (pad_new == PAD_UP) { if (cheat_i != 2) cheat_i = 1; }   /* UP UP UP still counts as UP UP */
            else cheat_i = 0;
            if (cheat_i == CHEAT_LEN) {
                cheat = 1; sfx(SFX_CHEAT);
                vb_begin(0x2000 + (19 << 5) + 12, 8); for (k = 0; k < 8; ++k) vb_byte("CHEAT ON"[k]);
            }
        }
        if (++blink == 32) { blink = 0; vb_begin(0x2000 + (18 << 5) + 11, 10); for (k = 0; k < 10; ++k) vb_byte(' '); }
        else if (blink == 16) { vb_begin(0x2000 + (18 << 5) + 11, 10); for (k = 0; k < 10; ++k) vb_byte("PUSH START"[k]); }
    }
    music_stop();
    sfx(SFX_POWER);
    wait_frames(30);
}
void game_over(void) {
    ppu_off();
    nmi_ctrl = 0x88;
    load_pal(card_pal); clear_nt(); hide_sprites();
    center_str(11, "GAME OVER");
    center_str(19, "BARRY WILL WAIT FOR YOU");
    oam_i = 4; draw_barry_at(116, 124, 0, 0, 0); finish_oam();   /* safe and sound */
    scroll_lo = 0; scroll_hi = 0;
    ppu_on();
    music_play(mus_death_p, mus_death_t);
    wait_frames(200);
}
void ending(void) {
    ppu_off();
    nmi_ctrl = 0x98;
    load_pal(title_pal); clear_nt(); hide_sprites();
    center_str(2, "BARRY MADE IT HOME!");
    portrait_screen(5);
    center_str(17, "GOOD GIRL, BARRY.");
    put_str(0x2000 + (20 << 5) + 9, "SCORE ");
    for (k = 0; k < 6; ++k) PPUDATA = '0' + score[k];
    center_str(22, "FOR BARRY, 2011-2026");
    center_str(24, "THANK YOU FOR PLAYING");
    center_str(26, "PUSH START");
    scroll_lo = 0; scroll_hi = 0;
    ppu_on();
    music_play(mus_clear_p, mus_clear_t);
    do { frame(); } while (!(pad_new & PAD_START));
}

void main(void) {
    unsigned char r;
    nmi_ctrl = 0x88;
    apu_init();
    PPUCTRL = 0x88;
    while (1) {
        title();
        lives = 3; cur_lv = 0; bones = 0; powered = cheat ? 2 : 0; start_col = 0;
        for (k = 0; k < 6; ++k) score[k] = 0;
        while (1) {
            card();
            r = play_level(0);
            /* rescued by the balloons: costs a life; show the card (new count), then back to the checkpoint */
            while (r == 2 && --lives) { music_stop(); if (cheat) powered = 2; card(); r = play_level(1); }
            music_stop();
            if (r == 1) {
                ++cur_lv; start_col = 0;
                if (cur_lv == 3) { ending(); break; }
            } else {                         /* out of lives: back to the title, start over */
                powered = 0;
                game_over(); break;
            }
        }
    }
}
