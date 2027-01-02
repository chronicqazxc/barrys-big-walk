/* core_screens.c: cards, title, game over, stage clear, new stage.
   Part of game.c (one translation unit); not compiled on its own. */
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
