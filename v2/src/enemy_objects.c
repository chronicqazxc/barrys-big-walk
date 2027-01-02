/* enemy_objects.c: objects: spawning, enemy behaviour, update and drawing.
   Part of game.c (one translation unit); not compiled on its own. */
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
