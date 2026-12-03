// Lookahead bot: proves the levels can be finished. Usage: node planner.js [god] [maxFrames]
const path = require('path'), fs = require('fs');
const jsnes = require('C:/Users/chronicqazxc/comfy-tools/nes-test/node_modules/jsnes');
const { PNG } = require('C:/Users/chronicqazxc/comfy-tools/nes-test/node_modules/pngjs');
const rom = fs.readFileSync(path.join(__dirname, '..', 'build', 'barrys_big_walk.nes')).toString('binary');
const L = {};
for (const l of fs.readFileSync(path.join(__dirname, '..', 'build', 'labels.txt'), 'utf8').split('\n')) { const m = l.match(/^al ([0-9A-F]+) \._(\S+)/); if (m) L[m[2]] = parseInt(m[1], 16); }
const god = process.argv[2] === 'god';
const maxF = +(process.argv[3] || 30000);
let fb;
const nes = new jsnes.NES({ onFrame: b => { fb = b; }, onAudioSample: () => {} });
nes.loadROM(rom);
const C = jsnes.Controller;
const K = { A: C.BUTTON_A, B: C.BUTTON_B, S: C.BUTTON_START, R: C.BUTTON_RIGHT, L: C.BUTTON_LEFT };
const m = a => nes.cpu.mem[a];
let held = new Set();
function setKeys(keys) {
  for (const k of Object.keys(K)) {
    const w = keys.includes(k);
    if (w && !held.has(k)) { nes.buttonDown(1, K[k]); held.add(k); }
    if (!w && held.has(k)) { nes.buttonUp(1, K[k]); held.delete(k); }
  }
}
function step(keys) { if (god) nes.cpu.mem[L.inv] = 50; setKeys(keys); nes.frame(); }
const px = () => (m(L.px) | m(L.px + 1) << 8) >> 4;
const progress = () => m(L.cur_lv) * 100000 + (m(L.pstate) === 2 ? 50000 : 0) + px();
function save(name) {
  const png = new PNG({ width: 256, height: 240 });
  for (let i = 0; i < 256 * 240; i++) { const c = fb[i]; png.data[i*4] = c & 255; png.data[i*4+1] = (c >> 8) & 255; png.data[i*4+2] = (c >> 16) & 255; png.data[i*4+3] = 255; }
  fs.writeFileSync(path.join(__dirname, 'shots', name + '.png'), PNG.sync.write(png));
}
fs.mkdirSync(path.join(__dirname, 'shots'), { recursive: true });
let f = 0;
for (; f < 70; f++) step(f >= 60 ? ['S'] : []);
const lvlStart = {}; let deaths = 0, lastLv = -1, lastLives = m(L.lives);
// policies: each is a function of frame offset -> keys
const pol = {
  run:      t => ['R', 'B'],
  jump:     t => t < 26 ? ['R', 'B', 'A'] : ['R', 'B'],
  hop:      t => t < 12 ? ['R', 'A'] : ['R'],
  walk:     t => ['R'],
  wait:     t => [],
  jumpwalk: t => t < 26 ? ['R', 'A'] : ['R'],
  back:     t => ['L'],
};
const names = Object.keys(pol);
let cur = 'run', curT = 0, stuck = 0; const dbg = {};
while (f < maxF) {
  const lv = m(L.cur_lv), ps = m(L.pstate);
  if (lv !== lastLv) { lastLv = lv; console.log(`f${f} level ${lv + 1} start`); }
  if (lv >= 3 || (lv === 255)) break;
  if (ps !== 0) { step([]); f++; if (m(L.lives) < lastLives) { deaths++; } lastLives = m(L.lives); continue; }
  // decide every 6 frames
  if (f % 8 === 0) {
    const snap = JSON.parse(JSON.stringify(nes.toJSON())); const heldSnap = new Set(held);
    let best = null;
    const firsts = ['run', 'jump', 'walk', 'wait', 'jumpwalk'], seconds = ['run', 'jump', 'jumpwalk', 'wait', 'back'];
    for (const n of firsts) {
      for (const n2 of seconds) {
        let score = 0, dead = false;
        for (let t = 0; t < 80; t++) {
          step(t < 10 ? pol[n](curT * (n === cur) + t) : pol[n2](t - 10));
          if (m(L.pstate) === 1 || m(L.pstate) === 3) { dead = true; score = -1e7 + t; break; }
        }
        if (!dead) score = progress() - (n === 'wait' ? 40 : 0);
        if (!best || score > best[1]) best = [n, score];
        dbg[n + '/' + n2] = score;
        nes.fromJSON(JSON.parse(JSON.stringify(snap))); held = new Set(heldSnap);
        for (const k of Object.keys(K)) nes.buttonUp(1, K[k]); for (const k of held) nes.buttonDown(1, K[k]);
      }
    }
    if (best[0] !== cur) { cur = best[0]; curT = 0; }
    if (cur === 'wait') { stuck = (stuck||0) + 1; if (stuck === 40) { console.log('STUCK', f, px(), JSON.stringify(dbg)); save('stuck'); process.exit(0); } } else stuck = 0;
  }
  step(pol[cur](curT)); curT++; f++;
  if (m(L.lives) < lastLives) deaths++;
  lastLives = m(L.lives);
  if (f % 1500 === 0) console.log(`f${f} lv${m(L.cur_lv) + 1} px=${px()} lives=${m(L.lives)} bones=${m(L.bones)} policy=${cur}`);
  if (m(L.pstate) === 2 && !lvlStart[lv]) { lvlStart[lv] = 1; console.log(`f${f} level ${lv + 1} CLEARED`); save('clear_' + (lv + 1)); }
}
console.log(`end f${f} level=${m(L.cur_lv) + 1} deaths=${deaths} lives=${m(L.lives)}`);
for (let i = 0; i < 120; i++) step([]);
save('planner_end');
