/* enemy_state.c: object / enemy types and their arrays.
   Part of game.c (one translation unit); not compiled on its own. */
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
