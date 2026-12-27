"""Writes build/music/*.wav and index.html, imitating the NES pulse + triangle the game uses."""
import os, sys, wave, struct
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import music
OUT = os.path.join(HERE, 'build', 'music'); os.makedirs(OUT, exist_ok=True)
RATE = 22050
N = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
def freq(n):
    acc = {'#': 1, 'b': -1}.get(n[1], 0)
    return 440 * 2 ** ((12 * (int(n[2 if acc else 1:]) + 1) + N[n[0]] + acc - 69) / 12)

def voice(notes, t, tri):
    out, frames, ph = [], 0, 0.0
    for n, d in notes:
        vol, env = t['vol'], 0
        for f in range(d):
            if f and vol > 3:
                env += 1
                if env == t['decay']: env, vol = 0, vol - 1
            start = int(frames * RATE / 60); frames += 1
            for _ in range(int(frames * RATE / 60) - start):
                if n == 'R' or (tri and d - f <= 2): out.append(0.0); continue
                ph = (ph + freq(n) / RATE) % 1
                if tri: out.append((4 * abs(ph - .5) - 1) * .28)
                else:
                    duty = {0x30: .125, 0x70: .25, 0xB0: .5}[t['duty']]
                    out.append(((1 - duty) if ph < duty else -duty) * vol / 15 * .5)
    return out

rows = []
for key in music.ORDER + ['lullaby', 'stroll']:
    t = music.TUNES[key]
    loops = {'title': 2, 'lullaby': 6, 'light': 6, 'park': 2, 'dash': 4}.get(key, 2)
    mix = [a + b for a, b in zip(voice(t['mel'], t, False), voice(t['bass'], t, True))] * loops
    with wave.open(os.path.join(OUT, key + '.wav'), 'wb') as w:
        w.setparams((1, 2, RATE, 0, 'NONE', ''))
        w.writeframes(b''.join(struct.pack('<h', int(max(-1, min(1, s)) * 30000)) for s in mix))
    rows.append('<h3>%s</h3><audio controls src="%s.wav"></audio>' % (t['title'], key))
open(os.path.join(OUT, 'index.html'), 'w').write('<!doctype html><meta charset="utf-8"><title>Barry music</title><h2>Stage music preview</h2>' + ''.join(rows))
print('wrote', len(rows), 'tunes to', OUT)
