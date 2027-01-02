/* player_move.c: physics, player_update, collisions with objects, draw_player.
   Part of game.c (one translation unit); not compiled on its own. */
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
