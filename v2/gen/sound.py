# stage/title jingles and sound effects
# ---------------------------------------------------------------- music
CPU = 1789773
def midi(n):  # 'C4' style
    names = {'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}
    s = n[0]; i = 1; acc = 0
    if n[1] in '#b': acc = 1 if n[1] == '#' else -1; i = 2
    return 12 * (int(n[i:]) + 1) + names[s] + acc
def freq(m): return 440.0 * 2 ** ((m - 69) / 12)
def song(seq, tri=False, loop=True):
    out = []
    for item in seq:
        n, d = item
        if n == 'R':
            out += [d, 0x00, 0x80]
        else:
            f = freq(midi(n))
            p = round(CPU / ((32 if tri else 16) * f) - 1)
            assert p < 0x800, n
            out += [d, p & 0xFF, p >> 8]
    out.append(0xFF if loop else 0x00)
    return out
E = 9  # frames per eighth note (~200 bpm, pop-punk tempo)
def eighths(notes, d=E):
    seq = []
    for n in notes.split():
        if n.endswith('_q'): seq.append((n[:-2], d*2))
        else: seq.append((n, d))
    return seq
MEL = eighths("""
E5 E5 G5 E5 D5 C5 D5 E5   D5 D5 G5 D5 B4 G4 B4 D5   C5 C5 E5 C5 A4 C5 E5 A5   A4 C5 F5 E5 D5 C5 A4 G4
E5 G5 C6 G5 E5 G5 E5 C5   D5 G5 B5 G5 D5 G5 B4 D5   E5_q E5 D5 C5_q A4 C5     F5 E5 D5 C5 D5_q G4 R
""")
def bass_bar(root, oct_root):
    return [(root, E)] * 6 + [(oct_root, E), (root, E)]
BASS = []
for _ in range(2):
    BASS += bass_bar('C3', 'C4') + bass_bar('G2', 'G3') + bass_bar('A2', 'A3') + bass_bar('F2', 'F3')
CLEAR_MEL = eighths("C5 E5 G5 C6_q R G5 C6_q R R", 7) + [('E6', 40)]
CLEAR_BASS = eighths("C3 C3 C3 C3_q R G2 C3_q R R", 7) + [('C3', 40)]
DEATH_MEL = eighths("B4 F5 R F5 F5 E5 D5 C5_q E4 R E4 C4_q", 8)
DEATH_BASS = [('R', 8)]
TITLE_MEL = MEL
SONGS = {
 'mus_clear_p': song(CLEAR_MEL, loop=False), 'mus_clear_t': song(CLEAR_BASS, tri=True, loop=False),
 'mus_death_p': song(DEATH_MEL, loop=False), 'mus_death_t': song(DEATH_BASS, tri=True, loop=False),
 'mus_rescue_p': song(eighths("G4 C5 E5 G5 E5 C5 A4 D5 F5 A5 F5 D5 B4 D5 G5 B5 D6 B5 C6_q R E6 C6_q G6_q", 7), loop=False),
 'mus_rescue_t': song(eighths("C3_q C3_q F2_q F2_q G2_q G2_q C3_q R C3_q R C3_q", 7), tri=True, loop=False),
}
# SFX: pulse1 frames (vol, lo, hi) end 0xFF ; noise frames (vol, period) end 0xFF
def pper(m): return round(CPU / (16 * freq(m)) - 1)
def pulse_frames(lst):
    out = []
    for m, v in lst:
        p = pper(m) if isinstance(m, (int, float)) else pper(midi(m))
        out += [v, p & 0xFF, p >> 8]
    return out + [0xFF]
SFX_P = {
 'jump':  pulse_frames([(60 + i * 1.6, 10 - i // 2) for i in range(10)]),
 'bone':  pulse_frames([('B5', 10)] * 3 + [('E6', 10 - i) for i in range(9)]),
 'stomp': pulse_frames([(55 - i * 2, 12 - i) for i in range(8)]),
 'bump':  pulse_frames([('C3', 10)] * 3 + [('A2', 6)] * 3),
 # small-dog 'arf!': quick rise then fall (old low bark: D3 E3 F3 E3 D3 C3 A2 G2)
 'bark':  pulse_frames([('G4', 11), ('C5', 15), ('D5', 15), ('C5', 13), ('A4', 11), ('G4', 9), ('E4', 7), ('D4', 5), ('C4', 3)]),
 'power': pulse_frames([(n, 10) for n in ('C5','C5','E5','E5','G5','G5','C6','C6','E6','E6','G6','G6','C7','C7','C7')]),
 'hurt':  pulse_frames([(72 - i * 2, 10) for i in range(12)]),
 'oneup': pulse_frames([(n, 9) for n in ('E6','E6','E6','G6','G6','G6','E7','E7','E7','C7','C7','D7','D7','G7','G7','G7')]),
 'tick':  pulse_frames([('A6', 6), ('A6', 3)]),
 'pause': pulse_frames([('E6', 8)] * 4 + [('C6', 8)] * 4 + [('E6', 8)] * 4),
 'pop':   pulse_frames([(84 - i * 3, 12 - i) for i in range(6)]),
 # hit: small-dog 'ki-yi!' yelp, two short high cries
 'yelp':  pulse_frames([('C6', 13), ('F6', 15), ('A6', 15), ('G6', 12), ('E6', 9), ('E6', 0), ('E6', 0),
                        ('D6', 12), ('G6', 13), ('F6', 10), ('D6', 7), ('B5', 4)]),
 # falling into a pit: a long sliding 'aaah' downwards
 'fall':  pulse_frames([(86 - i * 0.8, 11 - i // 4) for i in range(26)]),
 # cheat code accepted: fast sparkly arpeggio run up, then a held high chord tone
 'cheat': pulse_frames([(n, 12) for n in ('G5','B5','D6','G6','A5','C#6','E6','A6','B5','D#6','F#6','B6') for _ in range(3)]
                       + [('B6', 13 - i // 3) for i in range(24)]),
}
SFX_N = {
 'stomp': [10, 0x0C, 8, 0x0D, 5, 0x0E, 0xFF],
 'bark':  [13, 0x03, 9, 0x04, 5, 0x05, 0xFF],   # raspy attack (old: 12,0x04 10,0x05 6,0x06)
 'bump':  [8, 0x0D, 4, 0x0E, 0xFF],
 'pop':   [12, 0x02, 6, 0x03, 0xFF],
}
