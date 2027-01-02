/* core_level.c: static HUD, level load, camera, pause.
   Part of game.c (one translation unit); not compiled on its own. */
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
