// lag profiler: per frame, did the game loop run? correlate with live objects / column streaming
const path = require('path'), fs = require('fs');
const jsnes = require('C:/Users/chronicqazxc/comfy-tools/nes-test/node_modules/jsnes');
const rom = fs.readFileSync(path.join(__dirname, '..', 'build', 'barrys_big_walk.nes')).toString('binary');
const L = {};
for (const l of fs.readFileSync(path.join(__dirname, '..', 'build', 'labels.txt'), 'utf8').split('\n')) { const m = l.match(/^al ([0-9A-F]+) \._(\S+)/); if (m) L[m[1] && m[2]] = parseInt(m[1], 16); }
const nes = new jsnes.NES({ onFrame: () => {}, onAudioSample: () => {} });
nes.loadROM(rom);
const B = jsnes.Controller; const m = a => nes.cpu.mem[a];
let last = 0; const stats = {};
for (let f = 0; f < 3000; f++) {
  nes.cpu.mem[L.lives] = 5;
  const start = f >= 60 && f < 64;
  start ? nes.buttonDown(1, B.BUTTON_START) : nes.buttonUp(1, B.BUTTON_START);
  if (f > 300) { nes.buttonDown(1, B.BUTTON_RIGHT); nes.buttonDown(1, B.BUTTON_B); ((f % 45) < 30) ? nes.buttonDown(1, B.BUTTON_A) : nes.buttonUp(1, B.BUTTON_A); }
  const nobj = [0,1,2,3,4,5,6,7].filter(i => m(L.o_t + i)).length;
  const colp = m(L.next_col);
  nes.frame();
  const loop = m(L.loop_cnt); const ran = (loop - last + 256) % 256; last = loop;
  if (f > 400 && m(L.pstate) === 0) {
    const key = 'obj' + nobj + (m(L.next_col) !== colp ? '+col' : '');
    stats[key] = stats[key] || [0, 0]; stats[key][0]++; if (ran === 0) stats[key][1]++;
  }
}
for (const k of Object.keys(stats).sort()) console.log(k, 'frames', stats[k][0], 'lagged', stats[k][1]);
