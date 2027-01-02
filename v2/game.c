/* Barry's Big Walk (new game) - an NES platformer starring Barry the Jack Russell.
   Stage 1-1 "Morning Park" and its secret room.  Build: build.sh (cc65).  Mapper 4 (MMC3).
   Movement, balloon rescue, bandana and duck are unchanged from the first game.  Maps: levels.py, art: v2art.py. */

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

extern unsigned char nmi_wait, nmi_ctrl, nmi_mask, nmi_split, scroll_lo, scroll_hi, frame_cnt, strip_chr, top_chr;
extern unsigned char col_pending, col_addr_hi, col_addr_lo, attr_addr_hi, attr_addr_lo, vbuf_len;
extern unsigned char col_buf[52], attr_buf[7], vbuf[64];
void __fastcall__ wait_frame(void);
unsigned char __fastcall__ pad_poll(void);

#define SOLID(t) (mt_solid[t])


/* ------------------------------------------------------------------ maps */
/* a map is copied from the data banks to work RAM: 8 header bytes, 32 palette bytes, 24 name bytes, burrows (col, type, dest, col),
   objects (col, row, type, param) ending with 255, the map offset, then 13 rows of metatiles */
#define WRAM ((unsigned char*)0x6000)
extern unsigned char mc_pages, mc_to;      /* mc_to stays 0 (maps, $6000) except while a tune is copied */
#define SONG_RAM ((unsigned char*)0x7800)
void __fastcall__ map_copy(unsigned int page);
void __fastcall__ chr_set(unsigned char first);
#define B_ROOM 0
#define B_EXIT 4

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
/* title SELECT: 0 = MODE A (only the duck gives the bark), 1 = MODE B (Barry can always bark). Kept until power-off/reset. */
unsigned char mode_b;
const unsigned char cheat_seq[CHEAT_LEN] = { PAD_UP, PAD_UP, PAD_DOWN, PAD_DOWN, PAD_LEFT, PAD_RIGHT, PAD_LEFT, PAD_RIGHT, PAD_B, PAD_A };
unsigned char score[6];
unsigned int timer;
unsigned char time_tick, hud_dirty;
unsigned char* lv_rows[13];
unsigned char lv_w, lv_goal, lv_check, n_bur;
const unsigned char *lv_obj, *obj_p, *lv_bur, *lv_pal;
unsigned char cur_map, base_map, cp_col, b_type, b_dest, b_col;
unsigned int keep_time;
/* 1-1: star = frames of tennis-ball dash left; multi_n = hits left in the carrot brick; rung = the bell was rung */
unsigned int star;
unsigned char coat;   /* 0 = his own colours; 1..4 = all of him in sprite palette coat-1 (the tomato shimmer) */
unsigned char multi_n, rung;
/* a bumped block: its cell is an unseen solid (MT_GAP) while a sprite copy hops */
unsigned char bk_t, bk_col, bk_row, bk_tile;
unsigned char has_cont, cont_w, want_cont;   /* title screen; CONTINUE only matters once there are more worlds */
unsigned int px;
unsigned char on_ground, facing, anim, inv, bark_cd, pstate, ptimer;
/* hit reaction: ouch = frames left of the knockback hop (no control, hurt frame, dizzy stars);
   dazed = the hit costs a life, so the balloons come once he lands (he waits with the stars);
   falling = he dropped below the ground line into a pit (hurt frame + 'aaah'). */
unsigned char ouch, dazed, falling;
/* game feel: coyote = frames he may still jump after leaving a ledge; jbuf = an early A press is remembered;
   hitstop = freeze on a stomp; cam_lead = Barry's screen x (smaller when running, to see further ahead) */
#define COYOTE 7
#define JBUF 7
#define LEDGE 6
#define CORNER 5
unsigned char coyote, jbuf, hitstop, cam_lead, dust_t, dust_y;
unsigned int dust_x;
/* inertia: vx is in 1/16 px; vx_acc carries 1/256ths of that, so the rates below are in 1/4096 px per frame^2
   (the numbers of the 1985 original). run_t keeps the running top speed for a moment after B is let go
   (so a bark does not slow him); skid = he is braking to turn round. */
#define ACC_WALK 0x98
#define ACC_RUN  0xE4
#define FRICT    0x30   /* no direction held: 1 whole unit + this (0x130), a shorter slide than the original 0xD0 */
#define BRAKE    0xA0   /* the other direction held: 1 whole unit + this (0x1A0); 0xD0 in the air */
#define RUN_HOLD 10
unsigned char vx_acc, run_t, skid;
signed char maxv;          /* top running speed this frame */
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

#define MAXO 10
/* 1..4 = the object types of levels.py (all enemies) */
enum { O_PIGEON = 1, O_GULL, O_ROLY, O_MOLE, O_BONEPOP, O_TREAT,
       O_DUCK,    /* squeaky rubber duck power-up: 2nd box after the bandana, gives the bark wave */
       O_TOMATO,  /* a tomato: a short invincible dash */
       O_BARK, O_GOLD };
#define O_ENEMY O_MOLE
/* o_s: 0 normal, 1 squashed, 2 knocked out, 3 curled pill bug, 4 rolling ball */
unsigned char o_t[MAXO], o_s[MAXO], o_tm[MAXO], o_y[MAXO], o_base[MAXO], o_p[MAXO];
unsigned int o_x[MAXO];
signed char o_vx[MAXO], o_vy[MAXO];

/* ------------------------------------------------------------------ sound */
const unsigned char *mp_p, *mp_t, *mp_p0, *mp_t0, *sp_p, *sn_p;
unsigned char mt_p, mt_tri, mvol, menv, mus_paused, sp_hi;
unsigned char m_duty = 0x70, m_vol = 9, m_decay = 3;     /* lead tone and loudness of the current tune */

void apu_init(void) {
    APU(0x15) = 0x0F; APU(0x17) = 0x40;
    APU(0x01) = 0x08; APU(0x05) = 0x08;
    APU(0x00) = 0x30; APU(0x04) = 0x30; APU(0x08) = 0x80; APU(0x0C) = 0x30;
}
#pragma codesize (push, 100)
void music_play(const unsigned char* p, const unsigned char* tr) {
    mp_p = mp_p0 = p; mp_t = mp_t0 = tr; mt_p = 1; mt_tri = 1; mus_paused = 0;
    m_duty = 0x70; m_vol = 9; m_decay = 3;
}
/* copy a title or stage tune to work RAM (PPU off, like every map_copy) */
void song_load(unsigned char n) {
    mc_pages = song_pages[n]; mc_to = 0x18; map_copy(song_page[n]); mc_to = 0;
}
void song_start(void) {           /* the tune that was loaded last, from its beginning */
    music_play(SONG_RAM + 6, SONG_RAM + (SONG_RAM[4] | ((unsigned int)SONG_RAM[5] << 8)));
    m_duty = SONG_RAM[0]; m_vol = SONG_RAM[1]; m_decay = SONG_RAM[2];
}
void dash_start(void) {
    music_play(mus_dash_p, mus_dash_t);
    m_duty = DASH_DUTY; m_vol = DASH_VOL; m_decay = DASH_DECAY;
}
#pragma codesize (pop)
void music_stop(void) {
    mp_p = 0; mp_t = 0; APU(0x04) = 0x30; APU(0x08) = 0x80;
}
#pragma codesize (push, 200)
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
                    mvol = m_vol; menv = 0;
                    APU(0x04) = m_duty | mvol; APU(0x06) = mp_p[1]; APU(0x07) = mp_p[2] | 0xF8;
                }
                mp_p += 3;
            }
        } else if (mvol > 3) {
            if (++menv == m_decay) { menv = 0; --mvol; APU(0x04) = m_duty | mvol; }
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
#pragma codesize (pop)
#pragma codesize (push, 100)
void sfx(unsigned char id) { sp_p = sfx_ptab[id]; sn_p = sfx_ntab[id]; sp_hi = 0xFF; }
#pragma codesize (pop)
#pragma codesize (push, 200)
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
#pragma codesize (pop)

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

/* ------------------------------------------------------------------ HUD / score */
#pragma codesize (push, 100)
void add_score(unsigned char pos, unsigned char n) {
    score[pos] += n;
    for (; pos; --pos) { while (score[pos] > 9) { score[pos] -= 10; ++score[pos - 1]; } }
    if (score[0] > 9) score[0] = 9;
    hud_dirty |= 1;
}
#pragma codesize (pop)
#pragma codesize (push, 200)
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
#pragma codesize (pop)
void got_bone(void) {
    add_score(4, 1);
    if (++bones >= 100) { bones = 0; ++lives; sfx(SFX_ONEUP); } else sfx(SFX_BONE);
    hud_dirty |= 2;
}

/* ------------------------------------------------------------------ objects */
unsigned char spawn_obj(unsigned char type, unsigned int x, unsigned char yy) {
    for (k = 0; k < MAXO; ++k) {
        if (!o_t[k]) {
            o_t[k] = type; o_x[k] = x; o_y[k] = yy; o_base[k] = yy; o_p[k] = 0;
            o_vx[k] = -1; o_vy[k] = 0; o_s[k] = 0; o_tm[k] = 0;
            return k;
        }
    }
    return 0xFF;
}

void spawn_due(void) {
    static unsigned char c, n, type;
    c = (cam_x >> 4) + 17;
    while (obj_p[0] != 255 && obj_p[0] <= c) {
        type = obj_p[2];
        n = spawn_obj(type, (unsigned int)obj_p[0] << 4, (obj_p[1] + 2) << 4);
        if (n != 0xFF) {
            if (type == O_PIGEON) o_base[n] = 0;
            else if (type == O_MOLE) { o_x[n] += 8; o_vx[n] = 0; }   /* o_base = the mailbox top; he starts inside */
        }
        obj_p += 4;
    }
}

void obj_rearm(unsigned char from_col) {
    obj_p = lv_obj;
    while (obj_p[0] != 255 && obj_p[0] < from_col) obj_p += 4;
}
/* Barry is left of object n */
unsigned char barry_left(unsigned char n) { return ux + 4 < o_x[n]; }
#pragma codesize (push, 200)
void fall_step(unsigned char n) {
    unsigned char bottom;
    bottom = o_y[n] + 16;
    if (o_vy[n] >= 0 && SOLID(tile_at(o_x[n] + 8, bottom))) { o_y[n] = (bottom & 0xF0) - 16; o_vy[n] = 0; }
    else { if (o_vy[n] < 4 && !(frame_cnt & 1)) ++o_vy[n]; o_y[n] += o_vy[n]; }
}
#pragma codesize (pop)
#pragma codesize (push, 200)

#pragma codesize (push, 200)
void walker(unsigned char n, unsigned char h) {
    unsigned int ex, front;
    unsigned char bottom, tp;
    tp = o_t[n];
    if (tp == O_TREAT || tp == O_DUCK || tp == O_TOMATO || (frame_cnt & 1)) o_x[n] += o_vx[n];   /* power-up items move every frame */
    ex = o_x[n];
    front = o_vx[n] > 0 ? ex + 15 : ex;
    if (SOLID(tile_at(front, o_y[n] + (h >> 1)))) o_vx[n] = -o_vx[n];
    bottom = o_y[n] + h;
    if (SOLID(tile_at(ex + 8, bottom))) {
        o_y[n] = (bottom & 0xF0) - h; o_vy[n] = 0;
        if (tp == O_ROLY && !SOLID(tile_at(o_vx[n] > 0 ? ex + 16 : ex - 1, bottom))) o_vx[n] = -o_vx[n];
    } else {
        if (o_vy[n] < 4) ++o_vy[n];
        o_y[n] += o_vy[n];
    }
}
#pragma codesize (pop)

/* walking pigeon: walks, and (param 1) every couple of seconds flaps up for a short flight.
   o_base = 0xFF while flying. */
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
    if (o_p[n] && o_vy[n] == 0 && ++o_tm[n] >= 90 + (n << 3)) { o_base[n] = 0xFF; o_vy[n] = -2; o_tm[n] = 0; }
}

/* a knocked-out enemy tumbles off the screen */
void kill_obj(unsigned char n) { o_s[n] = 2; o_vy[n] = -4; o_tm[n] = 0; }
/* the mole lives in a mailbox: hidden, up, looking round, down.  He stays in while Barry is on or beside it. */
#define mole_hidden(n) (o_y[n] + 6 > o_base[n])
void mole(unsigned char n) {
    switch (o_vy[n]) {
    case 0:
        if (++o_tm[n] >= 100) {
            if (ux + 52 > o_x[n] && ux < o_x[n] + 36) o_tm[n] = 70;
            else { o_vy[n] = 1; o_tm[n] = 0; }
        }
        break;
    case 1: if (frame_cnt & 1) { if (--o_y[n] + 16 <= o_base[n]) o_vy[n] = 2; } break;
    case 2: if (++o_tm[n] >= 70) { o_tm[n] = 0; o_vy[n] = 3; } break;
    default: if (frame_cnt & 1) { if (++o_y[n] >= o_base[n]) o_vy[n] = 0; } break;
    }
}
#pragma codesize (push, 200)
void objects_update(void) {
    static unsigned char n, m, tp;
    for (n = 0; n < MAXO; ++n) {
        tp = o_t[n];
        if (!tp) continue;
        if (o_x[n] + 48 < cam_x || o_x[n] > cam_x + 320) { o_t[n] = 0; if (tp == O_TOMATO) band_pal(); continue; }
        if (o_s[n] == 1) { if (++o_tm[n] > 30) o_t[n] = 0; continue; }
        if (o_s[n] == 2) {
            if (++o_tm[n] & 1) ++o_vy[n];
            o_y[n] += o_vy[n];
            if (o_y[n] >= 232 && o_vy[n] > 0) o_t[n] = 0;
            continue;
        }
        switch (tp) {
        case O_PIGEON: pigeon(n); break;
        case O_ROLY:
            if (o_s[n] == 0) walker(n, 16);
            else if (o_s[n] == 3) {                    /* curled up for five seconds */
                if ((frame_cnt & 1) && ++o_tm[n] >= 150) { o_s[n] = 0; o_vx[n] = -1; }
                fall_step(n);
            } else {                                   /* rolling ball */
                if (o_tm[n]) --o_tm[n];
                o_x[n] += o_vx[n];
                if (SOLID(tile_at(o_vx[n] > 0 ? o_x[n] + 15 : o_x[n], o_y[n] + 8))) { o_vx[n] = -o_vx[n]; sfx(SFX_BUMP); }
                fall_step(n);
                if (o_x[n] + 8 < cam_x || o_x[n] > cam_x + 264) { o_t[n] = 0; break; }
                for (m = 0; m < MAXO; ++m) {
                    if (m != n && o_t[m] && o_t[m] <= O_ENEMY && o_s[m] == 0 && !(o_t[m] == O_MOLE && mole_hidden(m)) &&
                        o_x[n] + 14 >= o_x[m] && o_x[n] <= o_x[m] + 14 &&
                        o_y[n] + 14 >= o_y[m] && o_y[n] <= o_y[m] + 14) { kill_obj(m); add_score(3, 2); sfx(SFX_STOMP); }
                }
            }
            break;
        case O_GULL:                                   /* flying pigeon: a wave flight */
            --o_x[n];
            o_y[n] = o_base[n] - 8 + crow_wave[(o_tm[n] >> 1) & 31];
            ++o_tm[n];
            break;
        case O_MOLE: mole(n); break;
        case O_TREAT: if (o_tm[n] < 16) { ++o_tm[n]; --o_y[n]; o_vx[n] = 1; } else walker(n, 8); break;
        case O_DUCK:                            /* rises out of the box, hops, then slides like the bandana */
            if (o_tm[n] < 16) { ++o_tm[n]; --o_y[n]; o_vx[n] = 1; if (o_tm[n] == 16) o_vy[n] = -5; }
            else if (o_vy[n] < 0) { o_y[n] += o_vy[n]; o_x[n] += o_vx[n]; if (++o_tm[n] & 1) ++o_vy[n]; }
            else walker(n, 16);
            break;
        case O_TOMATO:                           /* rises out of the box, then bounces along */
            if (o_tm[n] < 16) { ++o_tm[n]; --o_y[n]; o_vx[n] = 1; if (o_tm[n] == 16) o_vy[n] = -4; }
            else if (o_vy[n] < 0) { o_y[n] += o_vy[n]; o_x[n] += o_vx[n]; if (++o_tm[n] & 1) ++o_vy[n]; }
            else { walker(n, 16); if (o_vy[n] == 0 && SOLID(tile_at(o_x[n] + 8, o_y[n] + 16))) { o_vy[n] = -4; --o_y[n]; } }
            break;
        case O_GOLD:
            if (o_tm[n] < 16) --o_y[n];
            if (++o_tm[n] > 48) o_t[n] = 0;
            break;
        case O_BONEPOP:
            o_y[n] -= 3; if (++o_tm[n] > 10) o_t[n] = 0; break;
        case O_BARK:
            o_x[n] += o_vx[n];
            if (++o_tm[n] > 18) { o_t[n] = 0; break; }
            for (m = 0; m < MAXO; ++m) {
                tp = o_t[m];
                if (!tp || tp > O_ENEMY || o_s[m] == 1 || o_s[m] == 2) continue;
                if (tp == O_MOLE && mole_hidden(m)) continue;
                if (o_x[n] + 14 >= o_x[m] && o_x[n] <= o_x[m] + 14 &&
                    o_y[n] + 14 >= o_y[m] + 2 && o_y[n] <= o_y[m] + 14) {
                    kill_obj(m); o_t[n] = 0; add_score(3, 2); sfx(SFX_STOMP); break;
                }
            }
            continue;
        }
        if (o_y[n] >= 232 && o_t[n] != O_BONEPOP && o_vy[n] >= 0) { if (o_t[n] == O_TOMATO) band_pal(); o_t[n] = 0; }
    }
}
#pragma codesize (pop)

/* one 8x8 sprite at a signed screen x (clipped, kept below the HUD) */
#pragma codesize (push, 200)
void spr_clip(int sx, unsigned char sy, unsigned char tile, unsigned char attr) {
    if (sx < 0 || sx > 255 || sy < 28 || sy >= 232) return;
    spr((unsigned char)sx, sy, tile, attr);
}
#pragma codesize (pop)

/* the pigeon's yellow beak and brown feet, over its grey body.  Arguments in globals: this runs for every pigeon,
   every frame.  pb_i = frame pair in spr_pbit.  Skipped on the very edge of the screen. */
unsigned char pb_i, pb_y, pb_f;
int pb_x;
#pragma codesize (push, 200)
void pigeon_bits(void) {
    static unsigned char x;
    if (pb_x < 0 || pb_x > 247 || pb_y >= 224) return;
    x = (unsigned char)pb_x;
    q_a = 3 | pb_f;
    q_x = (pb_f & 0x40) ? x + 8 : x;
    q_y = (pb_f & 0x80) ? pb_y + 8 : pb_y;
    q_t = spr_pbit[pb_i]; spr_q();
    q_t = spr_pbit[pb_i + 1];
    if (q_t) {
        q_x = x + 4;
        q_y = (pb_f & 0x80) ? pb_y : pb_y + 8;
        spr_q();
    }
}
#pragma codesize (pop)
void objects_draw(void) {
    unsigned char k;
    static unsigned char n, fl, tp, a, yy;
    static int sx;
    static unsigned char rot, i, crowd;
    rot += 3; if (rot >= MAXO) rot -= MAXO;          /* rotate the order so a crowded line flickers, never hides */
    crowd = 0; for (i = 0; i < MAXO; ++i) if (o_t[i]) ++crowd;
    crowd = crowd > 5;                                 /* many objects: no white shine (cosmetic), keeps the game at full speed */
    for (i = 0; i < MAXO; ++i) {
        n = i + rot; if (n >= MAXO) n -= MAXO;
        tp = o_t[n];
        if (!tp) continue;
        sx = (int)o_x[n] - (int)cam_x;
        yy = o_y[n];
        fl = (o_s[n] == 2) ? 0x80 : 0;
        a = o_vx[n] > 0 ? 0x40 : 0;
        switch (tp) {
        case O_PIGEON:       /* frames: walk, walk, fly, fly, squashed */
            k = (o_s[n] == 1) ? 16 : (o_base[n] == 0xFF) ? ((frame_cnt & 4) ? 8 : 12) : ((frame_cnt & 8) ? 0 : 4);
            draw_meta(sx, yy, spr_pigeon + k, 2, SPAL_BIRD | fl | a);
            if (o_s[n] != 1) { pb_x = sx; pb_y = yy; pb_i = k >> 1; pb_f = fl | a; pigeon_bits(); }
            break;
        case O_GULL:
            k = (frame_cnt & 8) ? 8 : 12;
            draw_meta(sx, yy, spr_pigeon + k, 2, SPAL_BIRD | fl);
            pb_x = sx; pb_y = yy; pb_i = k >> 1; pb_f = fl; pigeon_bits();
            break;
        case O_ROLY:
            if (o_s[n] == 4) { draw_meta(sx, yy, spr_roly2, 2, (frame_cnt & 4) ? SPAL_HOG : (0xC0 | SPAL_HOG)); if (!crowd) draw_shine(sx, yy, spr_roly2s, (frame_cnt & 4) ? 0 : 0xC0); }
            else if (o_s[n] == 3) { draw_meta(sx, yy, spr_roly2, 2, SPAL_HOG); if (!crowd) draw_shine(sx, yy, spr_roly2s, 0); }
            else { draw_meta(sx, yy, spr_roly1 + ((frame_cnt & 8) ? 4 : 0), 2, SPAL_HOG | fl | a); if (!crowd) draw_shine(sx, yy, spr_roly1s + ((frame_cnt & 8) ? 4 : 0), fl | a); }
            break;
        case O_MOLE:         /* drawn behind the background, so the mailbox hides his lower part */
            if (o_s[n] == 2 || yy < o_base[n]) {
                draw_meta(sx, yy, spr_mole, 2, o_s[n] == 2 ? (0x80 | SPAL_MOLE) : (0x20 | SPAL_MOLE));
                if (!crowd) draw_shine(sx, yy, spr_moles, o_s[n] == 2 ? 0x80 : 0x20);
            }
            break;
        case O_BONEPOP: draw_meta(sx, yy - 8, spr_bone_it, 2, SPAL_CARROT); if (!crowd) draw_shine(sx, yy - 8, spr_bone_its, 0); break;
        case O_GOLD: draw_meta(sx, yy - 8, spr_bone_it, 2, (frame_cnt & 4) ? SPAL_CARROT : 1); if (!crowd) draw_shine(sx, yy - 8, spr_bone_its, 0); break;
        case O_TREAT: draw_meta(sx, yy, spr_treat_it, 1, 1); break;
        case O_DUCK: draw_meta(sx, yy, spr_duck_it, 2, 3 | (o_vx[n] < 0 ? 0x40 : 0)); break;
        case O_TOMATO: draw_meta(sx, yy, spr_tomato, 2, SPAL_TOMATO); break;
        case O_BARK: draw_meta(sx, yy, spr_bark_spr, 2, 1 | (o_vx[n] < 0 ? 0x40 : 0)); break;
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
    vy = -44; on_ground = 0; coyote = 0; jbuf = 0; ouch = 22; sfx(SFX_YELP);
    if (powered) { --powered; inv = 100; band_pal(); }   /* duck -> bandana -> plain */
    else dazed = 1;                                   /* the balloons come once he has landed */
}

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

/* dust puffs at his feet (take-off, hard landing, skid) */
void dust(void) { dust_t = 8; dust_x = ux + 8; dust_y = y + 9; }
/* a step he only just missed (feet at most LEDGE px under its top): lift him onto it. x = the side he moves to */
unsigned char ledge(unsigned int x) {
    static int ny;
    if (on_ground || vy < 0 || ((y + 15) & 15) >= LEDGE) return 0;
    ny = ((y + 15) & 0xFFF0) - 16;
    if (SOLID(tile_at(x, ny + 3))) return 0;
    y = ny; py = y << 4; vy = 0;
    return 1;
}
/* only one corner of his head clips a plain block: slide him past it (question boxes are still hit) */
unsigned char corner(unsigned char t1, unsigned char t2) {
    static unsigned char d;
    static unsigned int x;
    if (SOLID(t1) && !SOLID(t2) && !is_hidden(t2)) {
        if (is_box(t1)) return 0;
        d = 16 - ((unsigned char)(ux + 7) & 15);
        if (d > CORNER || SOLID(tile_at(ux + 19 + d, y + 3))) return 0;
        x = ux + d;
    } else if (SOLID(t2) && !SOLID(t1) && !is_hidden(t1)) {
        if (is_box(t2)) return 0;
        d = ((unsigned char)(ux + 16) & 15) + 1;
        if (d > CORNER || ux < cam_x + d || SOLID(tile_at(ux + 4 - d, y + 3))) return 0;
        x = ux - d;
    } else return 0;
    ux = x; px = x << 4;
    return 1;
}
/* rate is in 1/256 of a vx unit: returns 1 when the fraction carries into a whole unit */
unsigned char sub_step(unsigned char rate) {
    vx_acc += rate;
    return vx_acc < rate;
}
/* momentum: he takes a while to reach top speed, slides on when let go, and must skid to a stop before turning.
   In the air the rates are halved (except the first, slow steps) and nothing slows him. */
void run_physics(void) {
    static signed char v;
    static unsigned char moving, left, air, was, rate;
    was = skid; skid = 0;
    air = !on_ground;
    moving = pad & (PAD_LEFT | PAD_RIGHT);
    left = moving ? (pad & PAD_LEFT) != 0 : vx < 0;
    v = left ? -vx : vx;                     /* speed toward the held (or current) direction */
    if (!moving) {
        if (on_ground && v) { v -= 1 + sub_step(FRICT); if (v < 0) v = 0; }
    } else if (v < 0) {
        v += air ? sub_step(0xD0) : 1 + sub_step(BRAKE);
        if (v > 0) v = 0;
        if (on_ground && v < -8) skid = 1;
    } else {
        facing = left;                       /* he only turns once the old speed is gone */
        if (v < maxv) {
            rate = maxv > 25 ? ACC_RUN : ACC_WALK;
            if (air && v >= 12) rate >>= 1;
            if (v < 2) v = 2;
            v += sub_step(rate);
        } else if (!air && v > maxv) --v;   /* in the air the take-off speed is kept, B or not */
    }
    vx = left ? -v : v;
    if (skid) {
        if (!was) sn_p = sfxn_skid;
        if (!(frame_cnt & 3)) dust();
    }
}

#pragma codesize (push, 100)
void player_update(void) {
    static unsigned char t1, t2, col, row;
    static unsigned int cx;
    if (pad & PAD_B) run_t = RUN_HOLD; else if (run_t) --run_t;
    maxv = run_t || star ? 40 : 25;     /* about 2.5 and 1.6 px per frame */
    run_physics();
    if (pad_new & PAD_A) jbuf = JBUF; else if (jbuf) --jbuf;
    if (jbuf && coyote) {
        vy = (vx > 32 || vx < -32) ? -84 : -76; on_ground = 0; coyote = 0; jbuf = 0; falling = 0; sfx(SFX_JUMP);
        dust();
    }
    /* holding A: a floatier rise and a short hang at the top; letting go drops him */
    if ((pad & PAD_A) && vy < 12) vy += (vy < -12) ? 3 : 2; else vy += 6;
    if (vy > 64) vy = 64;
    if (bark_cd) --bark_cd;
    if ((pad_new & PAD_B) && !bark_cd && (mode_b || powered == 2)) {   /* bark wave: the duck, or MODE B */
        if (pad & (PAD_LEFT | PAD_RIGHT)) facing = (pad & PAD_LEFT) != 0;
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
        if (SOLID(tile_at(ux + 19, y + 3)) || (SOLID(tile_at(ux + 19, y + 15)) && !ledge(ux + 19))) {
            ux = ((ux + 19) & 0xFFF0) - 20; px = ux << 4; vx = 0;
        }
    } else if (vx < 0) {
        if (SOLID(tile_at(ux + 4, y + 3)) || (SOLID(tile_at(ux + 4, y + 15)) && !ledge(ux + 4))) {
            ux = ((ux + 4) | 15) + 1 - 4; px = ux << 4; vx = 0;
        }
    }
    /* vertical */
    t2 = !on_ground && vy > 44;                    /* a hard landing raises dust */
    py += vy;
    if (py < 0) { py = 0; vy = 0; }
    y = py >> 4;
    if (vy >= 0) {
        if (SOLID(tile_at(ux + 6, y + 16)) || SOLID(tile_at(ux + 17, y + 16))) {
            y = ((y + 16) & 0xFFF0) - 16; py = y << 4; vy = 0; on_ground = 1;
            if (t2) dust();
        } else on_ground = 0;
    } else {
        t1 = tile_at(ux + 7, y + 2);
        t2 = tile_at(ux + 16, y + 2);
        if ((SOLID(t1) || SOLID(t2) || is_hidden(t1) || is_hidden(t2)) && !corner(t1, t2)) {
            cx = ux + 12;
            row = ((y + 2) >> 4) - 2;
            col = cx >> 4;
            t = get_tile(col, row);
            if (!SOLID(t) && !is_hidden(t)) {
                col = (SOLID(t1) || is_hidden(t1)) ? (ux + 7) >> 4 : (ux + 16) >> 4; t = get_tile(col, row);
            }
            bump(col, row, t);
            y = (((y + 2) | 15) + 1) - 2; py = y << 4; vy = 0;
        }
    }
    /* carrots in the air */
    check_bone(ux + 8, y + 6); check_bone(ux + 16, y + 6); check_bone(ux + 12, y + 13);
    if (on_ground && vx) anim += (vx < 0 ? -vx : vx) >> 1; else anim = 0;   /* legs follow the speed */
    if (on_ground) { falling = 0; coyote = COYOTE; } else if (coyote) --coyote;
    if (y >= 200 && !on_ground && vy > 0 && !falling && !coyote) { falling = 1; ouch = 0; sfx(SFX_FALL); }   /* in a pit */
    if (y >= 236) { rescue(); return; }   /* fell into a pit: the balloons catch him */
    if (!rung && (tile_at(ux + 20, y + 3) == MT_BELL || tile_at(ux + 8, y + 3) == MT_BELL ||
                  tile_at(ux + 20, y + 15) == MT_BELL || tile_at(ux + 8, y + 15) == MT_BELL)) {   /* the bell: any touch */
        rung = 1; add_score(2, 5); sfx(SFX_ONEUP);
        confetti_burst((unsigned char)(ux + 12 - cam_x), 72, 80);
    }
    if (cur_map == base_map && lv_check != 255 && (ux >> 4) >= lv_check && cp_col < lv_check) { cp_col = lv_check; sfx(SFX_TICK); }
    if (lv_goal != 255 && ux + 12 >= ((unsigned int)lv_goal << 4) + 12 && on_ground) {
        pstate = 2; ptimer = 0; vx = 0; music_play(mus_clear_p, mus_clear_t);
        return;
    }
    if (on_ground && (pad_new & PAD_DOWN) && !ouch) try_burrow();
}
#pragma codesize (pop)
void __fastcall__ bounce(signed char v) { vy = v; hitstop = 3; jbuf = 0; }
void collide_objects(void) {
    static unsigned char n, pt, pb, tp, stomp, drop;
    static unsigned int pl, pr;
    pl = ux + 4; pr = ux + 19; pt = y + 2; pb = y + 15;
    drop = vy > 0;
    for (n = 0; n < MAXO; ++n) {
        tp = o_t[n];
        if (!tp || o_s[n] == 1 || o_s[n] == 2) continue;
        if (tp <= O_ENEMY) {
            if (tp == O_MOLE && mole_hidden(n)) continue;
            if (!(pr >= o_x[n] + 2 && pl <= o_x[n] + 13 && pb >= o_y[n] + 4 && pt <= o_y[n] + 15)) continue;
            stomp = drop && pb < o_y[n] + 12;
            if (star) { kill_obj(n); add_score(3, 2); sfx(SFX_STOMP); }     /* dashing: everything goes flying */
            else if (tp == O_ROLY) {
                if (o_s[n] == 3) {                         /* kick the curled ball away */
                    o_s[n] = 4; o_vx[n] = (o_x[n] + 8 > ux + 12) ? 2 : -2; o_tm[n] = 24; sfx(SFX_BUMP);
                    if (stomp) bounce(-48);
                } else if (stomp) {                        /* curl up / stop a rolling ball */
                    o_s[n] = 3; o_tm[n] = 0; bounce((pad & PAD_A) ? -72 : -48); add_score(3, 1); sfx(SFX_STOMP);
                } else if (o_s[n] == 0 || !o_tm[n]) hurt(o_x[n] + 8 > ux + 12);
            } else if (stomp) {
                if (tp == O_PIGEON && o_base[n] != 0xFF) { o_s[n] = 1; o_tm[n] = 0; } else kill_obj(n);
                bounce((pad & PAD_A) ? -72 : -48);
                add_score(3, 1); sfx(SFX_STOMP);
            } else hurt(o_x[n] + 8 > ux + 12);
        } else if (tp == O_TREAT || tp == O_DUCK || tp == O_TOMATO) {
            if (pr >= o_x[n] && pl <= o_x[n] + 15 && pb >= o_y[n] && pt <= o_y[n] + (tp == O_TREAT ? 7 : 15)) {
                if (tp == O_TOMATO) { star = 480; band_pal(); dash_start(); }
                else if (tp == O_DUCK) { powered = 2; band_pal(); }
                else if (!powered) powered = 1;
                o_t[n] = 0; add_score(2, 1); sfx(SFX_ONEUP);
            }
        }
    }
}

unsigned char family;  /* this stage has the couple */
void draw_player(void) {
    int sx;
    unsigned char f, sy;
    if (pstate == 2 && ptimer > (family ? 200 : 0) && lv_goal != 255) return;   /* into his house, after the hug */
    if (pstate == 3 || pstate == 4) return;           /* in the rescue basket (drawn by draw_rig) */
    if (pstate == 5 && ptimer > 20) return;
    if (py < 0 || (py >> 4) >= 240) return;
    if (dust_t) {
        --dust_t;
        sx = (int)dust_x - (int)cam_x;
        spr_clip(sx - 8 + dust_t, dust_y, DUST_TILE, 2);
        spr_clip(sx + 8 - dust_t, dust_y, DUST_TILE, 0x42);
    }
    if (inv && (frame_cnt & 2)) return;
    sx = (int)(px >> 4) - (int)cam_x;
    sy = py >> 4;
    if (!on_ground) f = 3;
    else if (skid) f = 1;                             /* skid: legs braced, still facing the old way */
    else if (vx) f = (anim & 0x40) ? 0 : (anim & 0x80) ? 2 : 1;
    else f = 0;
    if (pstate == 0 && bark_cd > 12) f = 4;          /* bark frame for the first 12 frames after B */
    if (ouch || falling) f = 5;                       /* hurt: ear up, eyes squeezed, yelping */
    if (ouch || dazed) draw_stars(sx, sy);
    if (pstate == 5) sy += ptimer >> 1;
    /* like the star in Super Mario: the whole dog cycles through the four palettes, slower as it runs out */
    if (star) coat = (((unsigned char)(star >> (star > 90 ? 1 : 3))) & 3) + 1;
    draw_barry_at(sx, sy, f, facing, powered);
    coat = 0;
}

/* ------------------------------------------------------------------ screens */
void draw_hud_static(void) {
    unsigned char c;
    put_str(0x2023, "BARRY"); put_str(0x202B, "CARROT"); put_str(0x2032, "WORLD"); put_str(0x203A, "TIME");
    vram_adr(0x204B); PPUDATA = HUDBONE_TILE; PPUDATA = 'x';
    vram_adr(0x2053); PPUDATA = '1' + (cur_lv >> 2); PPUDATA = '-'; PPUDATA = '1' + (cur_lv & 3);
    vram_adr(0x2060 + 30); PPUDATA = HUDDOT_TILE;
    vram_adr(0x23C0); for (c = 0; c < 8; ++c) PPUDATA = (c == 2) ? 0x15 : 0x55;   /* carrot icon (col 11, row 2) uses the soil palette 0 */
}

void load_level(void) {
    static unsigned char c, cam_col;
    static const unsigned char* p;
    ppu_off();                       /* NMI off: map_copy swaps the program bank that holds the NMI handler */
    nmi_ctrl = 0x88;
    mc_pages = map_pages[cur_map];
    map_copy(map_page[cur_map]);
    lv_w = WRAM[0]; timer = (unsigned int)WRAM[2] * 10;
    lv_goal = WRAM[4]; lv_check = WRAM[5]; n_bur = WRAM[6];
    lv_bur = WRAM + 64; lv_obj = lv_bur + (n_bur << 2);
    for (p = lv_obj; p[0] != 255; p += 4) ;
    lv_map = WRAM + (p[1] | ((unsigned int)p[2] << 8));
    for (c = 0; c < 13; ++c) lv_rows[c] = (unsigned char*)lv_map + (unsigned int)c * lv_w;
    lv_pal = WRAM + 8;
    chr_set(WRAM[61]); ppu_read((unsigned char*)0x7000, 768);   /* the metatile tables */
    chr_set(WRAM[62]); chr_bg(WRAM[60]);                       /* sprites, background tiles */
    if (keep_time) { timer = keep_time; keep_time = 0; }
    vbuf_len = 0; col_pending = 0; build_half = 0;
    for (c = 0; c < MAXO; ++c) o_t[c] = 0;
    cam_col = start_col;
    if (cam_col > lv_w - 16) cam_col = lv_w - 16;
    cam_x = (unsigned int)cam_col << 4;
    px = (cam_x + 40) << 4; py = 192 << 4; vx = 0; vy = 0; ux = cam_x + 40; y = 192;
    facing = 0; inv = 0; bark_cd = 0; pstate = 0; ptimer = 0; on_ground = 1; anim = 0; ouch = 0; dazed = 0; falling = 0;
    coyote = 0; jbuf = 0; hitstop = 0; dust_t = 0; cam_lead = 112; run_t = 0; skid = 0;
    star = 0; multi_n = 8; rung = 0; bk_t = 0;
    time_tick = 0; hud_dirty = 7;
    obj_rearm(cam_col);
    load_pal(lv_pal);
    vram_adr(0x3F17); PPUDATA = band_col();
    clear_nt();
    draw_hud_static();
    for (c = 0; c < 17; ++c) if (cam_col + c < lv_w) { build_col(cam_col + c); write_col_direct(); }
    next_col = cam_col + 17;
    hide_sprites();
    OAM[0] = 23; OAM[1] = SPR0_TILE; OAM[2] = 0x20; OAM[3] = 240;
    song_load(map_song[cur_map]);
    scroll_lo = cam_x & 0xFF; scroll_hi = (cam_x >> 8) & 1;
    nmi_split = 24;                                /* scanline of the split: just under the HUD */
    ppu_on();
}

#pragma codesize (push, 200)
void camera_update(void) {
    unsigned int maxc, tgt;
    maxc = ((unsigned int)lv_w << 4) - 256;
    if (frame_cnt & 1) {                       /* running: ease him back to see further ahead */
        if (vx > 28) { if (cam_lead > 96) --cam_lead; }
        else if (cam_lead < 112) ++cam_lead;
    }
    if (ux > cam_x + cam_lead) {
        tgt = ux - cam_lead;
        if (tgt > cam_x + 4) tgt = cam_x + 4;
        cam_x = tgt;
        if (cam_x > maxc) cam_x = maxc;
    }
    if (!col_pending && next_col < lv_w && ((unsigned int)next_col << 4) < cam_x + 288) {
        if (!build_half) { build_col_tiles(next_col); build_half = 1; }
        else { build_col_attr(next_col); build_half = 0; col_pending = 1; ++next_col; }
    }
}
#pragma codesize (pop)
void pause_loop(void) {
    mus_paused = 1; APU(0x04) = 0x30; APU(0x08) = 0x80;
    sfx(SFX_PAUSE);
    do { frame(); } while (!(pad_new & PAD_START));
    mus_paused = 0;
}

/* every stage ends with a woman and a man kneeling to hug Barry at the goal */
#pragma codesize (push, 100)
void draw_person(int sx, unsigned char sy, const unsigned char* tl, unsigned char body, unsigned char flip) {
    draw_meta(sx, sy, tl, 1, 3 | flip);
    draw_meta(sx, sy + 8, tl + 2, 2, body | flip);
}
/* the meeting, t = frames since it began: 0-59 they walk up, 60-199 they kneel and squeeze him while hearts rise,
   from 200 they stand up and wave.  Drawn before Barry in the sprite list, so their arms are in front of him. */
void draw_family(unsigned char t) {
    static int x;
    static unsigned char y, i, h, q;
    x = (int)(px >> 4) - (int)cam_x;
    y = (unsigned char)(py >> 4) - 8;              /* feet where Barry's are */
    /* her dress and his shirt are pastel purple, after the website: the enemies' palette (SP2) is borrowed for it at the goal */
    if (t == 1) { vb_begin(0x3F19, 3); vb_byte(0x0F); vb_byte(0x30); vb_byte(0x33); }
    if (t < 60) {                                  /* walking in from both sides, with a little bob */
        q = ((unsigned char)(60 - t) * 2) / 3;
        h = y - ((t >> 3) & 1);
        draw_person(x - 8 - q, h, (t & 8) ? spr_mum_walk : spr_mum_wave, 2, 0);
        draw_person(x + 17 + q, h, (t & 8) ? spr_dad_walk : spr_dad_wave, 2, 0x40);
    } else if (t < 200) {
        if (x >= 0 && x < 220) {
            for (i = 0; i < 3; ++i) {              /* hearts floating up */
                h = (unsigned char)(t + i * 21) & 63;
                spr((unsigned char)x + 2 + i * 9, y - 6 - (h >> 1), spr_heart[0], 1);
            }
        }
        q = (t & 16) ? 3 : 0;                      /* squeeze, let go, squeeze */
        draw_person(x - 10 + q, y, spr_mum_hug, 2, 0);
        draw_person(x + 18 - q, y, spr_dad_hug, 2, 0x40);
    } else {
        h = y - ((t >> 2) & 1);
        draw_person(x - 9, h, spr_mum_wave, 2, 0);
        draw_person(x + 18, h, spr_dad_wave, 2, 0x40);
    }
}
#pragma codesize (pop)

/* returns 1 = stage cleared, 2 = rescued by the balloons (costs a life; restart at the checkpoint), 3 = burrow.
   arrive = 1: the balloons lower Barry to his start position first; 2: he pops out of a burrow. */
unsigned char play_level(unsigned char arrive) {
    load_level();
    song_start();
    for (k = 0; k < MAXCF; ++k) cf_t[k] = 0;
    if (arrive == 1) { rescue_pal(1); pstate = 4; rig_phase = 0; rig_x = (int)(px >> 4) - (int)cam_x; rig_y = -24; }
    else if (arrive == 2) inv = 90;
    family = cur_map == base_map;                 /* every stage, not its secret rooms */
    while (1) {
        if ((pad_new & PAD_START) && pstate == 0) pause_loop();
        if (hitstop) {                             /* a few frozen frames make a stomp land */
            --hitstop;
            if (pad_new & PAD_A) jbuf = JBUF;
        } else if (pstate == 0) {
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
                if (pstate == 0 && !ouch && !dazed) collide_objects();
                if (star) {
                    if (!--star && pstate == 0) song_start();
                }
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
        } else if (pstate == 5) {                      /* down the burrow */
            if (++ptimer > 32) return 3;
        } else {
            ++ptimer;
            if (ptimer > 60) {
                if (timer) {
                    k = timer > 3 ? 3 : timer; timer -= k;
                    add_score(4, 5 * k); hud_dirty |= 4;
                    if (!(ptimer & 3)) sfx(SFX_TICK);
                    ptimer = 61;
                } else if (ptimer > (family ? 250 : 150)) return 1;   /* time for the hug */
            }
        }
        oam_i = 4;
        if (family && pstate == 2 && ptimer > 20 && ptimer <= 200) {     /* at the goal too */
            /* ptimer waits at 61 while the time bonus counts, so the squeeze runs on the loop counter */
            draw_family(ptimer < 80 ? (ptimer - 20) : 60 + (loop_cnt & 127));
        }
        draw_player();
        if (pstate == 4 && rig_phase) draw_barry_at(rig_x, 192, 0, facing, powered);
        if (pstate == 3 && rig_phase == 3) {         /* waits for the balloons: dazed after a hit */
            if (dazed) draw_stars(rig_x, py >> 4);
            draw_barry_at(rig_x, py >> 4, dazed ? 5 : 0, facing, powered);
        }
        if (pstate == 3 || pstate == 4) draw_rig(rig_x + (crow_wave[(frame_cnt >> 1) & 31] >> 2) - 2, rig_y,
                                  !((pstate == 4 && rig_phase) || (pstate == 3 && rig_phase == 3)));
        bk_step();
        objects_draw();
        confetti_tick();
        finish_oam();
        hud_update();
        scroll_lo = cam_x & 0xFF; scroll_hi = (cam_x >> 8) & 1; ++loop_cnt;
        frame();
    }
}

#pragma codesize (push, 100)
void center_str(unsigned char row, const char* s) {
    unsigned char n = 0;
    while (s[n]) ++n;
    put_str(0x2000 + ((unsigned int)row << 5) + ((32 - n) >> 1), s);
}
#pragma codesize (pop)
#pragma codesize (push, 100)
void card(void) {
    ppu_off();
    nmi_ctrl = 0x88;
    mc_pages = 1; map_copy(map_page[cur_map]);      /* for the stage name */
    load_pal(card_pal);
    if (powered == 2) { vram_adr(0x3F17); PPUDATA = DUCK_BAND_COL; }
    clear_nt(); hide_sprites();
    put_str(0x2000 + (9 << 5) + 11, "WORLD ");
    PPUDATA = '1' + (cur_lv >> 2); PPUDATA = '-'; PPUDATA = '1' + (cur_lv & 3);
    center_str(11, (const char*)WRAM + 40);
    vram_adr(0x2000 + (16 << 5) + 16); PPUDATA = 'x'; PPUDATA = ' ';
    if (lives >= 100) PPUDATA = '0' + lives / 100;
    if (lives >= 10) PPUDATA = '0' + (lives / 10) % 10;
    PPUDATA = '0' + lives % 10;
    if (cur_lv == 0 && start_col == 0) center_str(22, "HELP BARRY WALK HOME!");
    oam_i = 4; draw_barry_at(104, 124, 0, 0, powered); finish_oam();
    scroll_lo = 0; scroll_hi = 0;
    ppu_on();
    wait_frames(150);
}
#pragma codesize (pop)
/* after a game over the title also offers to continue at the world reached (SELECT switches) */
void menu_marks(void) {
    vb_begin(0x2000 + (16 << 5) + 6, 1); vb_byte(want_cont ? '-' : ' ');
    vb_begin(0x2000 + (17 << 5) + 6, 1); vb_byte(want_cont ? ' ' : '-');
}

/* title / ending: a whole nametable (tiles + attributes, 1 KB) stored in CHR-ROM, background from the title set */
void put_block(const unsigned char* p, unsigned int n) { do { PPUDATA = *p++; } while (--n); }
void screen_nt(unsigned char unit) {
    ppu_off();
    chr_set(unit); ppu_read((unsigned char*)0x7400, 1024); chr_set(SPR_UNIT0);
    chr_bg(TITLE_UNIT);
    nmi_ctrl = 0x88;
    load_pal(title_pal); hide_sprites();
    vram_adr(0x2000); put_block((unsigned char*)0x7400, 1024);   /* (cc65 2.18 miscompiles the loop inlined here) */
}
/* title: the top (logo, photo, text) stands still, the strip below line TITLE_SPLIT scrolls 512 px of Imado
   at night (riverside, then shrine).  Barry runs in place and hops to catch a carrot every 256 px. */
#define TITLE_SPLIT 142
const unsigned char hop[16] = {0, 5, 9, 13, 16, 19, 21, 23, 24, 23, 21, 19, 16, 13, 9, 5};
const unsigned char run_cycle[4] = {1, 0, 2, 0};
unsigned int title_x;
unsigned char title_t;
void title_sprites(void) {
    static unsigned char p, y, fr;
    title_x = (title_x + 2) & 511;
    scroll_lo = (unsigned char)title_x; scroll_hi = (unsigned char)(title_x >> 8);
    p = ++title_t & 127;                            /* 128 frames = one carrot */
    y = 211; fr = run_cycle[(p >> 2) & 3];
    if (p >= 52 && p < 84) { y -= hop[(p - 52) >> 1]; fr = 3; }
    oam_i = 4;
    draw_barry_at(96, y, fr, 0, 0);
    if (p < 68) { draw_meta(248 - (p << 1), 186, spr_bone_it, 2, SPAL_CARROT); draw_shine(248 - (p << 1), 186, spr_bone_its, 0); }
    finish_oam();
}
const char mode_name[2][15] = { "SELECT  MODE A", "SELECT  MODE B" };
void title(void) {
    unsigned char blink = 0;
    screen_nt(NT_TITLE_UNIT);                      /* leaves the town screen in work RAM for $2400 */
    chr_set(NT_TOWN_UNIT); ppu_read((unsigned char*)0x7400, 1024); chr_set(SPR_UNIT0); chr_bg(TITLE_UNIT);
    nmi_ctrl = 0x88;
    vram_adr(0x2400); put_block((unsigned char*)0x7400, 1024);
    title_x = 0; title_t = 0;
    title_sprites();
    song_load(SONG_TITLE);
    want_cont = has_cont;
    if (has_cont) {
        put_str(0x2000 + (16 << 5) + 8, "CONTINUE WORLD "); PPUDATA = '1' + cont_w;
        put_str(0x2000 + (17 << 5) + 8, "NEW GAME  ");
        vram_adr(0x2000 + (16 << 5) + 6); PPUDATA = '-';
    }
    else put_str(0x2000 + (3 << 5) + 9, mode_name[mode_b]);
    if (cheat) put_str(0x2000 + (14 << 5) + 23, "CHEAT ON");
    scroll_lo = 0; scroll_hi = 0;
    ppu_on();
    top_chr = TITLE_UNIT; strip_chr = STRIP_UNIT;
    nmi_split = TITLE_SPLIT;
    song_start();
    cheat_i = 0;
    while (1) {
        frame();
        title_sprites();
        if (pad_new & PAD_START) break;
        if (has_cont && (pad_new & PAD_SELECT)) { want_cont ^= 1; menu_marks(); sfx(SFX_TICK); continue; }
        if (!has_cont && (pad_new & PAD_SELECT)) {
            mode_b ^= 1; sfx(SFX_TICK);
            vb_begin(0x2000 + (3 << 5) + 9, 14); for (k = 0; k < 14; ++k) vb_byte(mode_name[mode_b][k]);
            continue;
        }
        if (pad_new && !cheat) {                 /* cheat code: a wrong button restarts the sequence */
            if (pad_new == cheat_seq[cheat_i]) ++cheat_i;
            else if (pad_new == PAD_UP) { if (cheat_i != 2) cheat_i = 1; }   /* UP UP UP still counts as UP UP */
            else cheat_i = 0;
            if (cheat_i == CHEAT_LEN) {
                cheat = 1; sfx(SFX_CHEAT);
                vb_begin(0x2000 + (14 << 5) + 23, 8); for (k = 0; k < 8; ++k) vb_byte("CHEAT ON"[k]);
            }
        }
        if (has_cont) ;                          /* the menu sits where PUSH START blinks */
        else if (++blink == 32) { blink = 0; vb_begin(0x2000 + (16 << 5) + 11, 10); for (k = 0; k < 10; ++k) vb_byte(' '); }
        else if (blink == 16) { vb_begin(0x2000 + (16 << 5) + 11, 10); for (k = 0; k < 10; ++k) vb_byte("PUSH START"[k]); }
    }
    music_stop();
    sfx(SFX_POWER);
    wait_frames(30);
}
#pragma codesize (push, 100)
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
#pragma codesize (pop)

/* The clear card. Carried into the next stage: score, lives, bandana / duck, carrots (all left alone by new_stage).
   Only the last stage says MORE WALKS SOON and goes back to the title; the others go on to the next stage card. */
#pragma codesize (push, 100)
#define LAST_STAGE() (cur_lv == N_STAGES - 1)
void stage_clear(void) {
    static unsigned char n;
    ppu_off();
    nmi_ctrl = 0x88;
    load_pal(card_pal); clear_nt(); hide_sprites();
    put_str(0x2000 + (9 << 5) + 8, "STAGE ");
    PPUDATA = '1' + (cur_lv >> 2); PPUDATA = '-'; PPUDATA = '1' + (cur_lv & 3);
    put_str(0x2000 + (9 << 5) + 17, " CLEAR!");
    center_str(19, "SCORE");
    vram_adr(0x2000 + (20 << 5) + 13);
    for (n = 0; n < 6; ++n) PPUDATA = '0' + score[n];
    if (LAST_STAGE()) center_str(24, "MORE WALKS SOON");
    oam_i = 4; draw_barry_at(116, 116, 0, 0, powered); finish_oam();
    scroll_lo = 0; scroll_hi = 0;
    ppu_on();
    wait_frames(250);
}
#pragma codesize (pop)
/* stage lv from its start: the checkpoint and the secret room's return point belong to the old stage */
void new_stage(unsigned char lv) {
    cur_lv = lv; base_map = cur_map = stage_map[lv]; cp_col = 0; start_col = 0; keep_time = 0;
}
void main(void) {
    unsigned char r, back_col;
    nmi_ctrl = 0x88;
    apu_init();
    PPUCTRL = 0x88;
    while (1) {
        title();
        lives = 3; bones = 0; powered = cheat ? 2 : 0;
        for (k = 0; k < 6; ++k) score[k] = 0;
        new_stage(0);
        card();
        r = play_level(0);
        while (1) {
            music_stop();
            if (r == 3) {                           /* mailboxes: down into the secret room and back */
                if (b_type == B_ROOM) { back_col = b_col; keep_time = timer; cur_map = b_dest; start_col = 0; r = play_level(0); }
                else { keep_time = timer; cur_map = base_map; start_col = back_col; r = play_level(2); }
            } else if (r == 2) {                    /* rescued: costs a life, back to the checkpoint */
                if (!--lives) { powered = 0; game_over(); break; }
                powered = cheat ? 2 : 0;            /* equipment is lost; the cheat gives the duck back */
                cur_map = base_map; start_col = cp_col; keep_time = 0;
                card(); r = play_level(1);
            } else {                                /* cleared */
                stage_clear();
                if (LAST_STAGE()) break;
                new_stage(cur_lv + 1); card(); r = play_level(0);
            }
        }
    }
}
