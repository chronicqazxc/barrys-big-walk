// The ROM as a steppable game: recorded inputs (so any point can be replayed), text view for the LLM.
const fs = require('fs'), path = require('path');
const jsnes = require('jsnes');
const { PNG } = require('pngjs');

const rom = fs.readFileSync(path.join(__dirname, 'build', 'barrys_big_walk.nes')).toString('binary');
const L = {};
for (const l of fs.readFileSync(path.join(__dirname, 'build', 'labels.txt'), 'utf8').split('\n')) {
  const m = l.match(/^al ([0-9A-F]+) \._(\S+)/); if (m) L[m[2]] = parseInt(m[1], 16);
}
for (const n of ['px', 'py', 'vx', 'on_ground', 'pstate', 'lives', 'ouch', 'dazed', 'falling', 'lv_w', 'o_t', 'o_x', 'o_y', 'o_base', 'cur_lv', 'cur_map', 'base_map', 'start_col'])
  if (L[n] === undefined) throw new Error('label missing: ' + n);

const level = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'data', 'level_1-1.json'), 'utf8'));
const BUTTON = { a: 'BUTTON_A', b: 'BUTTON_B', start: 'BUTTON_START', right: 'BUTTON_RIGHT', left: 'BUTTON_LEFT', down: 'BUTTON_DOWN' };
const ENEMY = { 1: 'pigeon', 2: 'gull', 3: 'roly bug', 4: 'mole', 5: 'ember' };

function boot() {
  let fb;
  const nes = new jsnes.NES({ onFrame: b => { fb = b; }, onAudioSample: () => {} });
  nes.loadROM(rom);
  const held = new Set();
  const mem = () => nes.cpu.mem;
  const rd = (n, i = 0) => mem()[L[n] + i];
  const rd16 = (n, i = 0) => rd(n, i) | rd(n, i + 1) << 8;
  const inputs = [];                         // one key string per frame since the stage began
  const frame = keys => {
    for (const [k, b] of Object.entries(BUTTON)) {
      const want = keys.includes(k);
      if (want && !held.has(k)) { nes.buttonDown(1, jsnes.Controller[b]); held.add(k); }
      if (!want && held.has(k)) { nes.buttonUp(1, jsnes.Controller[b]); held.delete(k); }
    }
    nes.frame();
  };
  const idle = n => { for (let i = 0; i < n; i++) frame([]); };
  idle(60); for (let i = 0; i < 5; i++) frame(['start']); idle(60);
  for (const n of ['cur_lv', 'cur_map', 'base_map', 'start_col']) mem()[L[n]] = 0;
  idle(130);
  for (let i = 0; i < 60 && rd('lv_w') === 0; i++) idle(1);
  idle(10);
  if (rd('lv_w') !== level.w) throw new Error('stage 1-1 did not load (lv_w=' + rd('lv_w') + ')');
  const startLives = rd('lives');

  const g = {
    inputs,
    step(keys) { frame(keys); inputs.push(keys); },
    x: () => rd16('px') >> 4,                // world pixels
    y: () => rd16('py') >> 4,
    column: () => (g.x() + 12) >> 4,
    onGround: () => !!rd('on_ground'),
    won: () => rd('pstate') === 2,
    failed: () => rd('lives') < startLives || rd('pstate') === 3 || rd('pstate') === 5 || !!rd('ouch') || !!rd('dazed') || !!rd('falling'),
    enemies() {
      const out = [];
      for (let i = 0; i < 10; i++) {
        const t = rd('o_t', i);
        if (!ENEMY[t]) continue;
        const x = rd16('o_x', i * 2), y = rd('o_y', i);
        if (t === 4 && y >= rd('o_base', i)) continue;          // mole still inside its mailbox
        const dx = (x - g.x() - 4) / 16, dy = (y - g.y()) / 16;
        if (dx > -3 && dx < 14) out.push({ name: ENEMY[t], dx, dy, x, y });
      }
      return out;
    },
    view() {
      const bc = g.column(), br = (g.y() >> 4) - 2;
      const foes = g.enemies();
      const from = Math.max(0, bc - 3), to = Math.min(level.w, from + 18);
      const rows = level.rows.map((line, r) => {
        let s = '';
        for (let c = from; c < to; c++) {
          let ch = line[c];
          if (ch === 'X' || ch === 'H' || ch === 'x') ch = '.';
          if (foes.some(f => ((f.x + 8) >> 4) === c && ((f.y + 8) >> 4) - 2 === r)) ch = 'E';
          if (c === bc && r === br) ch = '@';
          s += ch;
        }
        return String(r).padStart(2) + ' ' + s;
      });
      const speed = (rd('vx') << 24 >> 24) / 16;
      return [
        `Barry: column ${bc} of goal column ${level.goal}, row ${br}, speed ${speed.toFixed(1)} px/frame, ${g.onGround() ? 'on the ground' : 'IN THE AIR'}.`,
        `Map columns ${from}..${to - 1} (left to right), rows top to bottom; @ is at column ${bc}:`,
        ...rows,
        foes.length ? 'Enemies: ' + foes.map(f => `${f.name} ${f.dx >= 0 ? f.dx.toFixed(1) + ' tiles ahead' : (-f.dx).toFixed(1) + ' tiles behind'}, ${Math.abs(f.dy) < 0.5 ? 'same height' : f.dy < 0 ? 'higher' : 'lower'}`).join('; ') : 'No enemies nearby.',
      ].join('\n');
    },
    screenshot(file) {
      const png = new PNG({ width: 256, height: 240 });
      for (let i = 0; i < 256 * 240; i++) {
        const c = fb[i];
        png.data[i * 4] = c & 255; png.data[i * 4 + 1] = (c >> 8) & 255; png.data[i * 4 + 2] = (c >> 16) & 255; png.data[i * 4 + 3] = 255;
      }
      fs.writeFileSync(file, PNG.sync.write(png));
    },
  };
  return g;
}

// a fresh game replayed up to the given inputs (the emulator is deterministic)
function replay(inputs) { const g = boot(); for (const k of inputs) g.step(k); return g; }

module.exports = { boot, replay, level };
