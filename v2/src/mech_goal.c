/* mech_goal.c: the family waiting at the goal of a stage.
   Part of game.c (one translation unit); not compiled on its own. */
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
