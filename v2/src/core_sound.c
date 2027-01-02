/* core_sound.c: music, tunes, sound effects.
   Part of game.c (one translation unit); not compiled on its own. */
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
