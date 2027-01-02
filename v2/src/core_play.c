/* core_play.c: play_level: the per-frame loop of a stage.
   Part of game.c (one translation unit); not compiled on its own. */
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
