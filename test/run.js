// Headless test: run the ROM in jsnes with scripted input, save screenshots and a state log.
const path = require('path');
const fs = require('fs');
const jsnes = require('C:/Users/chronicqazxc/comfy-tools/nes-test/node_modules/jsnes');
const { PNG } = require('C:/Users/chronicqazxc/comfy-tools/nes-test/node_modules/pngjs');
const rom = fs.readFileSync(path.join(__dirname, '..', 'build', 'barrys_big_walk.nes')).toString('binary');
const labels = {};
for (const l of fs.readFileSync(path.join(__dirname, '..', 'build', 'labels.txt'), 'utf8').split('\n')) {
  const m = l.match(/^al ([0-9A-F]+) \.(\S+)/); if (m) labels[m[2].replace(/^_/, "")] = parseInt(m[1], 16);
}
const script = JSON.parse(process.argv[2] || '{}');
const outdir = path.join(__dirname, 'shots'); fs.mkdirSync(outdir, { recursive: true });
let fb = null;
const nes = new jsnes.NES({ onFrame: b => { fb = b; }, onAudioSample: () => {} });
nes.loadROM(rom);
const B = jsnes.Controller;
const btn = { A: B.BUTTON_A, B: B.BUTTON_B, S: B.BUTTON_START, L: B.BUTTON_LEFT, R: B.BUTTON_RIGHT, U: B.BUTTON_UP, D: B.BUTTON_DOWN };
const mem = a => nes.cpu.mem[a];
const rd = n => mem(labels[n]);
const rd16 = n => mem(labels[n]) | (mem(labels[n] + 1) << 8);
function save(name) {
  const png = new PNG({ width: 256, height: 240 });
  for (let i = 0; i < 256 * 240; i++) {
    const c = fb[i]; png.data[i*4] = c & 255; png.data[i*4+1] = (c >> 8) & 255; png.data[i*4+2] = (c >> 16) & 255; png.data[i*4+3] = 255;
  }
  fs.writeFileSync(path.join(outdir, name + '.png'), PNG.sync.write(png));
}
// script: {frames:N, inputs:[[start,end,"RA"]...], shots:[frame...], log:every}
const held = new Set();
let lastLoop = rd('loop_cnt'), lastFc = rd('frame_cnt'), lagTotal = 0;
for (let f = 0; f < script.frames; f++) {
  const want = new Set();
  for (const [s, e, keys] of script.inputs) if (f >= s && f < e) for (const k of keys) want.add(k);
  if (script.auto) { // simple bot: hold right, run, jump periodically
    want.add('R'); want.add('B');
    if (!(nes.cpu.mem[labels.on_ground] && held.has('A'))) want.add('A');
  }
  for (const k of Object.keys(btn)) {
    if (want.has(k) && !held.has(k)) { nes.buttonDown(1, btn[k]); held.add(k); }
    if (!want.has(k) && held.has(k)) { nes.buttonUp(1, btn[k]); held.delete(k); }
  }
  if (script.inflives) nes.cpu.mem[labels.lives] = 5;
  if (script.god) nes.cpu.mem[labels.inv] = 50;
  for (const [pf, name, val, off] of (script.pokes || [])) if (pf === f) nes.cpu.mem[labels[name] + (off || 0)] = val;
  nes.frame();
  if (script.shots.includes(f)) save('f' + String(f).padStart(5, '0'));
  if (script.log && f % script.log === 0) {
    const loop = rd('loop_cnt'), fc = rd('frame_cnt');
    const dl = (loop - lastLoop + 256) % 256, df = (fc - lastFc + 256) % 256;
    lastLoop = loop; lastFc = fc;
    console.log(`f${f} lv=${rd('cur_lv')} lives=${rd('lives')} pstate=${rd('pstate')} px=${rd16('px') >> 4} py=${(rd16('py') << 16 >> 16) >> 4} cam=${rd16('cam_x')} time=${rd16('timer')} bones=${rd('bones')} ouch=${rd('ouch')} dazed=${rd('dazed')} fall=${rd('falling')} loops/frames=${dl}/${df}`);
  }
}
