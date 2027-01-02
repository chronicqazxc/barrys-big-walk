/* player_damage.c: balloon rescue trigger and being hurt.
   Part of game.c (one translation unit); not compiled on its own. */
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
