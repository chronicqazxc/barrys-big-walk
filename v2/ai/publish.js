// Puts the built ROM and the AI's run on the website:  ./build.sh && node publish.js
// Writes web/replay.json (the buttons for every video frame from power-on) and copies the ROM to release/,
// only if that run clears the stage on it. The two files belong together.
const fs = require('fs'), path = require('path'), jsnes = require('jsnes');
const here = f => path.join(__dirname, f);
const rom = fs.readFileSync(here('build/barrys_big_walk.nes'));
const lvW = parseInt(fs.readFileSync(here('build/labels.txt'), 'utf8').match(/^al ([0-9A-F]+) \._lv_w$/m)[1], 16);
const pstate = parseInt(fs.readFileSync(here('build/labels.txt'), 'utf8').match(/^al ([0-9A-F]+) \._pstate$/m)[1], 16);
const BUTTON = { a: 'BUTTON_A', b: 'BUTTON_B', start: 'BUTTON_START', right: 'BUTTON_RIGHT', left: 'BUTTON_LEFT', down: 'BUTTON_DOWN' };
const nes = new jsnes.NES({ onFrame() {}, onAudioSample() {} });
nes.loadROM(rom.toString('binary'));
const held = new Set(), all = [];
let won = false;
function frame(keys) {
  for (const [k, b] of Object.entries(BUTTON)) {
    const want = keys.includes(k);
    if (want && !held.has(k)) { nes.buttonDown(1, jsnes.Controller[b]); held.add(k); }
    if (!want && held.has(k)) { nes.buttonUp(1, jsnes.Controller[b]); held.delete(k); }
  }
  nes.frame(); all.push(keys);
  if (nes.cpu.mem[pstate] === 2) won = true;
}
const idle = n => { for (let i = 0; i < n; i++) frame([]); };
idle(360); for (let i = 0; i < 5; i++) frame(['start']); idle(190);       // a good look at the title, then the stage card
for (let i = 0; i < 60 && nes.cpu.mem[lvW] === 0; i++) idle(1);
idle(10);
const start = all.length;
for (const k of JSON.parse(fs.readFileSync(here('replay-1-1.json'), 'utf8'))) frame(k);
if (!won) throw new Error('the recorded run does not clear the stage on this ROM (see retime.js)');
idle(500);                                                                // the hug, then STAGE CLEAR
fs.writeFileSync(here('../web/replay.json'), JSON.stringify({ start, keys: all.map(k => k.join('+')) }));
fs.writeFileSync(here('../release/barrys_big_walk.nes'), rom);
console.log('published: ' + all.length + ' frames, stage starts at ' + start);
