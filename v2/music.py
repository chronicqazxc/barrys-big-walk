"""All stage tunes (original).  Used by gen_assets.py (into the ROM) and music_preview.py (WAV files).
A tune is (title, frames per eighth note, lead duty, lead volume, melody, bass).
Notes: 'C5' = one eighth, ':2' = that many eighths, R = rest.  Melody and bass must be the same length."""

def seq(txt, d):
    out = []
    for tok in txt.split():
        n, _, k = tok.partition(':')
        out.append((n, d * int(k or 1)))
    return out

# duty: 0x30 = 12.5% (thin, edgy), 0x70 = 25%, 0xB0 = 50% (round, soft)
TUNES = {}
import manifest

def tune(key, title, d, duty, vol, mel, bass, decay=3):     # decay = frames per volume step (bigger = longer notes)
    m, b = seq(mel, d), seq(bass, d)
    assert sum(x for _, x in m) == sum(x for _, x in b), (key, sum(x for _, x in m) // d, sum(x for _, x in b) // d)
    assert all(x < 255 for _, x in m + b), key
    TUNES[key] = dict(title=title, duty=duty, vol=vol, mel=m, bass=b, decay=decay)

# the lullaby line the user chose from their recording ("jajang jajang uri aga"), same speed, raised 3 semitones at the user's request.
# One line = four short-long beats: mi (low), la, la, do; it repeats.  The bass is our own.
tune('lullaby', 'Original lullaby (kept for the homecoming stage)', 22, 0xB0, 9,
     """B3 B3:2     E4 E4:2     E4 E4:2     G4 G4 R""",
     """B2:3        E3:3        B2:3        E3:2 R""", decay=12)

# title screen: bright but gentle (the user found the first, faster version noisy).  The hook (low note, up, higher)
# is the lullaby's three-note shape turned major (A major) and sped up
tune('title', 'Title - let us go, Barry', 9, 0xB0, 7,
     """E5 A5 C#6 A5 E6:2 C#6:2      D6 C#6 B5 A5 B5:2 E5:2
        E5 A5 C#6 A5 E6:2 F#6:2      E6 D6 C#6 B5 A5:2 R:2
        F#5 A5 D6 A5 F#6:2 D6:2      E5 A5 C#6 A5 E6:2 C#6:2
        D6 R D6 C#6 B5 C#6 D6 B5     A5:2 C#6 E6 A6:2 R:2""",
     """A2:2 E3:2 A2:2 E3:2      D3:2 A3:2 E3:2 B3:2
        A2:2 E3:2 A2:2 E3:2      E3:2 B3:2 A2:2 E3:2
        D3:2 A3:2 D3:2 A3:2      A2:2 E3:2 A2:2 E3:2
        E3:2 B3:2 E3:2 B3:2      A2:2 E3:2 A2:2 R:2""", decay=5)

# for stage 2 (not built yet): the lullaby exactly as in 'lullaby' (same notes and rhythm), an octave up, a bit faster, with a light bass
tune('light', 'Stage 2 - lullaby, light', 17, 0x70, 8,
     """B4 B4:2     E5 E5:2     E5 E5:2     G5 G5 R""",
     """B2 R:2      E3 R:2      B2 R:2      E3 R:2""", decay=7)

# 1-1 Morning Park: sunny sky, green hills, red pillar boxes - a bouncy G major walk with little bird-like hops
tune('park', '1-1 Morning Park - sunny walk', 11, 0x70, 8,
     """D5 G5 B5 R D6:2 B5:2         C6 B5 A5 G5 A5:2 D5:2
        D5 G5 B5 R E6:2 D6:2         C6 B5 A5 B5 G5:2 R:2
        E5 G5 C6 R E6:2 C6:2         D5 G5 B5 R D6:2 B5:2
        A5 R A5 B5 C6 B5 A5 F#5      G5:2 B5 D6 G6:2 R:2""",
     """G2:2 D3:2 G2:2 D3:2          D3:2 A3:2 D3:2 A3:2
        G2:2 D3:2 G2:2 D3:2          D3:2 A3:2 G2:2 D3:2
        C3:2 G3:2 C3:2 G3:2          G2:2 D3:2 G2:2 D3:2
        D3:2 A3:2 D3:2 A3:2          G2:2 D3:2 G2:2 R:2""", decay=4)

# 1-1 Morning Park (easy): a relaxed stroll, C major, soft tone, lots of air
tune('stroll', 'Chill stroll (not used now)', 13, 0xB0, 7,
     """E5:2 G5 A5 G5:2 E5:2   D5:2 E5 G5 E5:4        C5:2 E5 G5 A5:2 G5:2   E5:2 D5 C5 D5:4
        E5:2 G5 A5 C6:2 A5:2   G5:2 E5 D5 E5:4        F5:2 A5 G5 E5:2 C5:2   D5:2 E5 D5 C5:2 R:2""",
     """C3:2 R:2 G3:2 R:2      E3:2 R:2 B2:2 R:2      F3:2 R:2 C3:2 R:2     G2:2 R:2 D3:2 R:2
        C3:2 R:2 G3:2 R:2      A2:2 R:2 E3:2 R:2      F3:2 R:2 C3:2 R:2     G2:2 R:2 C3:2 R:2""")

# secret room: quiet, curious
tune('burrow', 'Secret room - quiet hideaway', 16, 0xB0, 6,
     """A4:2 R C5 E5:4        R:2 D5 C5 A4:4         G4:2 R A4 C5:4        R:2 E5 D5 A4:4""",
     """A2:4 E3:4             A2:4 E3:4              F2:4 C3:4             E2:4 A2:4""")

# 1-2 underground: creeping, D minor
tune('tunnel', '1-2 Underground - sneaking', 11, 0x70, 7,
     """D4 R F4 R A4 R G#4 A4   R:4 F4 E4 D4 R        D4 R F4 R A#4 R A4 G#4   A4:2 R:2 C#4 D4 R:2""",
     """D3 D3 R D3 A2 R C3 C#3  D3 D3 R D3 A2 R A2 C3   A#2 A#2 R A#2 F2 R G#2 A2   A2 A2 R A2 C#3 R D3 R""")

# 1-3 high places: light and airy, F major
tune('heights', '1-3 High places - breezy', 10, 0xB0, 8,
     """F5 A5 C6:2 A5 F5 G5:2   A5 G5 F5:2 D5 F5 C5:2   F5 A5 C6:2 D6 C6 A5:2   A#5 A5 G5:2 C6 E5 F5:2""",
     """F3:2 C4:2 F3:2 C4:2     D3:2 A3:2 A#2:2 F3:2    F3:2 C4:2 D3:2 A3:2     G2:2 D3:2 C3:2 F3:2""")

# 1-4 boss: tense, fast, E with a flat second
tune('boss', '1-4 Boss - tense', 7, 0x70, 10,
     """E5 R E5 F5 E5 R B4 R    E5 R E5 F5 G5 F5 E5 R    A5 R A5 A#5 A5 R E5 R    B5 A#5 A5 G5 F#5 F5 D#5 B4
        E5 F5 E5 F5 G5 F5 G5 G#5   A5 G#5 A5 G#5 A5 A#5 B5:2    C6 B5 G5 E5 C6 B5 G5 E5    B5 R F5 R D#5 R B4 R""",
     """E3 E3 F3 E3 E3 E3 F3 E3    E3 E3 F3 E3 G3 E3 F3 E3    A2 A2 A#2 A2 A2 A2 A#2 A2    B2 B2 C3 B2 B2 A2 G2 F#2
        E3 E2 E3 E2 F3 F2 F3 F2    A2 A3 A2 A3 A#2 A#3 B2 B3   C3 C3 C3 C3 C3 C3 C3 C3     B2 B2 B2 B2 B2 B2 D#3 F#3""")

# tomato dash (short invincibility): racing
tune('dash', 'Tomato dash - rush', 5, 0x70, 10,
     """C5 E5 G5 C6 G5 E5 C5 E5   D5 F5 A5 D6 A5 F5 D5 F5   E5 G5 B5 E6 B5 G5 E5 G5   F5 A5 C6 F6 G5 B5 D6 G6""",
     """C3 C4 C3 C4 C3 C4 C3 C4   D3 D4 D3 D4 D3 D4 D3 D4   E3 E4 E3 E4 E3 E4 E3 E4   F3 F4 F3 F4 G3 G4 G3 G4""")

ORDER = ['title', 'park', 'light', 'burrow', 'dash', 'tunnel', 'heights', 'boss']   # order in music_preview (the ROM takes 'title', the maps' tunes and 'dash')
# which tune each built map plays: 'music' in data/maps.json (order = map ids in the game).  'light' is kept for stage 2.
MAP_MUSIC = [m['music'] for m in manifest.MAPS]
