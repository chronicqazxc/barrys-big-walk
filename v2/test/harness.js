// Shared headless jsnes helpers: start(mapId) boots the ROM, presses START and swaps in the wanted map.
const path = require('path'), fs = require('fs');
// jsnes and pngjs are installed outside the repo; NES_MODULES overrides the node_modules folder
const modules = process.env.NES_MODULES || path.join(require('os').homedir(), 'comfy-tools', 'nes-test', 'node_modules');
const jsnes = require(path.join(modules, 'jsnes'));
const { PNG } = require(path.join(modules, 'pngjs'));
const root = path.join(__dirname, '..');
const build = process.env.NES_BUILD || path.join(root, 'build');
const shots = path.join(__dirname, 'shots'); fs.mkdirSync(shots, { recursive: true });
function start(id, opts = {}) {
  const rom = fs.readFileSync(path.join(build, 'barrys_big_walk.nes')).toString('binary');
  const L = {};
  for (const l of fs.readFileSync(path.join(build, 'labels.txt'), 'utf8').split('\n')) { const m = l.match(/^al ([0-9A-F]+) \._(\S+)/); if (m) L[m[2]] = parseInt(m[1], 16); }
  let fb;
  const nes = new jsnes.NES({ onFrame: b => { fb = b; }, onAudioSample: () => {} });
  nes.loadROM(rom);
  const C = jsnes.Controller;
  const K = { A: C.BUTTON_A, B: C.BUTTON_B, S: C.BUTTON_START, T: C.BUTTON_SELECT, R: C.BUTTON_RIGHT, L: C.BUTTON_LEFT, U: C.BUTTON_UP, D: C.BUTTON_DOWN };
  const held = new Set();
  const g = {
    nes, L, mem: () => nes.cpu.mem,
    rd: n => nes.cpu.mem[L[n]], rd16: n => nes.cpu.mem[L[n]] | nes.cpu.mem[L[n] + 1] << 8,
    wr: (n, v, o = 0) => { nes.cpu.mem[L[n] + o] = v & 255; },
    wr16: (n, v) => { nes.cpu.mem[L[n]] = v & 255; nes.cpu.mem[L[n] + 1] = (v >> 8) & 255; },
    step(keys = [], n = 1) {
      for (let i = 0; i < n; i++) {
        for (const k of Object.keys(K)) {
          const w = keys.includes(k);
          if (w && !held.has(k)) { nes.buttonDown(1, K[k]); held.add(k); }
          if (!w && held.has(k)) { nes.buttonUp(1, K[k]); held.delete(k); }
        }
        nes.frame();
      }
    },
    save(name) {
      const FCE = { 0x00: [117,117,117], 0x07: [125,8,0], 0x0F: [0,0,0], 0x10: [190,190,190], 0x16: [219,40,0], 0x17: [203,77,12],
                    0x1A: [0,170,0], 0x21: [60,190,255], 0x27: [255,154,56], 0x29: [130,211,16], 0x30: [255,255,255] };
      const map = new Map(Object.entries(FCE).map(([i, c]) => [nes.ppu.palTable.curTable[+i], c[0] | c[1] << 8 | c[2] << 16]));
      const png = new PNG({ width: 256, height: 240 });
      for (let i = 0; i < 256 * 240; i++) { const c = map.has(fb[i]) ? map.get(fb[i]) : fb[i]; png.data[i*4] = c & 255; png.data[i*4+1] = (c >> 8) & 255; png.data[i*4+2] = (c >> 16) & 255; png.data[i*4+3] = 255; }
      fs.writeFileSync(path.join(shots, name + '.png'), PNG.sync.write(png));
    },
    // put Barry on the ground at pixel x (the camera is moved there and the screen is redrawn by reloading)
  };
  g.step([], 60); g.step(['S'], 5); g.step([], 60);       // title -> world card
  if (!opts.stay) {
    const maps = require(path.join(root, 'data', 'maps.json')).maps;      // a room belongs to its stage
    const base = maps[id].room_of ? maps.findIndex(m => m.id === maps[id].room_of) : id;
    g.wr('cur_lv', maps[base].level); g.wr('cur_map', id); g.wr('base_map', base);
    g.wr('start_col', opts.col || 0);
    g.step([], 130);
    for (let i = 0; i < 60 && g.rd('lv_w') === 0; i++) g.step([]);
    g.step([], 10);
  }
  return g;
}
module.exports = { start };
