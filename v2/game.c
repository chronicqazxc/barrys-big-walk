/* Barry's Big Walk (new game) - an NES platformer starring Barry the Jack Russell.
   Stage 1-1 "Morning Park" and its secret room.  Build: build.sh (cc65).  Mapper 4 (MMC3).
   Movement, balloon rescue, bandana and duck are unchanged from the first game.  Maps: levels.py, art: v2art.py. */

#pragma static-locals (on)
#include "build/assets.h"

/* The code lives in src/, one prefix per owner: core_ (loop, screens, drawing, map, sound),
   player_, enemy_, mech_ (level mechanics).  All of it is one translation unit: the order below sets
   what is declared where and the layout of the ROM.  enemy_objects.c leaves one "codesize (push, 200)"
   open, so the files after it compile at 200 outside their own push blocks. */
#include "src/core_defs.h"
#include "src/core_state.c"
#include "src/enemy_state.c"
#include "src/core_sound.c"
#include "src/core_ppu.c"
#include "src/core_sprites.c"
#include "src/player_sprites.c"
#include "src/player_rig.c"
#include "src/mech_confetti.c"
#include "src/core_map.c"
#include "src/core_hud.c"
#include "src/enemy_objects.c"
#include "src/player_damage.c"
#include "src/mech_blocks.c"
#include "src/player_move.c"
#include "src/core_level.c"
#include "src/mech_goal.c"
#include "src/core_play.c"
#include "src/core_screens.c"

void main(void) {
    unsigned char r, back_col;
    nmi_ctrl = 0x88;
    apu_init();
    PPUCTRL = 0x88;
    while (1) {
        title();
        lives = 3; bones = 0; powered = cheat ? 2 : 0;
        for (k = 0; k < 6; ++k) score[k] = 0;
        new_stage(0);
        card();
        r = play_level(0);
        while (1) {
            music_stop();
            if (r == 3) {                           /* mailboxes: down into the secret room and back */
                if (b_type == B_ROOM) { back_col = b_col; keep_time = timer; cur_map = b_dest; start_col = 0; r = play_level(0); }
                else { keep_time = timer; cur_map = base_map; start_col = back_col; r = play_level(2); }
            } else if (r == 2) {                    /* rescued: costs a life, back to the checkpoint */
                if (!--lives) { powered = 0; game_over(); break; }
                powered = cheat ? 2 : 0;            /* equipment is lost; the cheat gives the duck back */
                cur_map = base_map; start_col = cp_col; keep_time = 0;
                card(); r = play_level(1);
            } else {                                /* cleared */
                stage_clear();
                if (LAST_STAGE()) break;
                new_stage(cur_lv + 1); card(); r = play_level(0);
            }
        }
    }
}
