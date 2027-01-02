/* core_defs.h: hardware registers, pad bits, crt0 externs, map and tune locations in work RAM.
   Part of game.c (one translation unit); not compiled on its own. */
#define PPUCTRL   (*(volatile unsigned char*)0x2000)
#define PPUMASK   (*(volatile unsigned char*)0x2001)
#define PPUSTATUS (*(volatile unsigned char*)0x2002)
#define PPUADDR   (*(volatile unsigned char*)0x2006)
#define PPUDATA   (*(volatile unsigned char*)0x2007)
#define APU(r)    (*(volatile unsigned char*)(0x4000 + (r)))
#define OAM       ((unsigned char*)0x0200)

#define PAD_A 0x80
#define PAD_B 0x40
#define PAD_SELECT 0x20
#define PAD_START 0x10
#define PAD_UP 0x08
#define PAD_DOWN 0x04
#define PAD_LEFT 0x02
#define PAD_RIGHT 0x01

extern unsigned char nmi_wait, nmi_ctrl, nmi_mask, nmi_split, scroll_lo, scroll_hi, frame_cnt, strip_chr, top_chr;
extern unsigned char col_pending, col_addr_hi, col_addr_lo, attr_addr_hi, attr_addr_lo, vbuf_len;
extern unsigned char col_buf[52], attr_buf[7], vbuf[64];
void __fastcall__ wait_frame(void);
unsigned char __fastcall__ pad_poll(void);

#define SOLID(t) (mt_solid[t])


/* ------------------------------------------------------------------ maps */
/* a map is copied from the data banks to work RAM: 8 header bytes, 32 palette bytes, 24 name bytes, burrows (col, type, dest, col),
   objects (col, row, type, param) ending with 255, the map offset, then 13 rows of metatiles */
#define WRAM ((unsigned char*)0x6000)
extern unsigned char mc_pages, mc_to;      /* mc_to stays 0 (maps, $6000) except while a tune is copied */
#define SONG_RAM ((unsigned char*)0x7800)
void __fastcall__ map_copy(unsigned int page);
void __fastcall__ chr_set(unsigned char first);
#define B_ROOM 0
#define B_EXIT 4

const unsigned char crow_wave[32] = { 8,10,11,13,14,15,16,16,16,16,15,14,13,11,10,8,
                                      8,6,5,3,2,1,0,0,0,0,1,2,3,5,6,8 };
