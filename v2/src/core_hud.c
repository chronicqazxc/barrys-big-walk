/* core_hud.c: score, HUD, carrot count.
   Part of game.c (one translation unit); not compiled on its own. */
/* ------------------------------------------------------------------ HUD / score */
#pragma codesize (push, 100)
void add_score(unsigned char pos, unsigned char n) {
    score[pos] += n;
    for (; pos; --pos) { while (score[pos] > 9) { score[pos] -= 10; ++score[pos - 1]; } }
    if (score[0] > 9) score[0] = 9;
    hud_dirty |= 1;
}
#pragma codesize (pop)
#pragma codesize (push, 200)
void hud_update(void) {
    if ((hud_dirty & 1) && vbuf_len < 48) {
        vb_begin(0x2043, 6); for (k = 0; k < 6; ++k) vb_byte('0' + score[k]); hud_dirty &= ~1;
    }
    if ((hud_dirty & 2) && vbuf_len < 56) {
        vb_begin(0x204D, 2); vb_byte('0' + bones / 10); vb_byte('0' + bones % 10); hud_dirty &= ~2;
    }
    if ((hud_dirty & 4) && vbuf_len < 54) {
        vb_begin(0x205B, 3);
        vb_byte('0' + timer / 100); vb_byte('0' + (timer / 10) % 10); vb_byte('0' + timer % 10);
        hud_dirty &= ~4;
    }
}
#pragma codesize (pop)
void got_bone(void) {
    add_score(4, 1);
    if (++bones >= 100) { bones = 0; ++lives; sfx(SFX_ONEUP); } else sfx(SFX_BONE);
    hud_dirty |= 2;
}
