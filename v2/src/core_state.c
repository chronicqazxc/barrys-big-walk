/* core_state.c: shared variables: zero page, game session, player, balloon rig, confetti.
   Part of game.c (one translation unit); not compiled on its own. */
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
