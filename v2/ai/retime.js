// Recorded inputs are one entry per video frame, and a rebuilt ROM can drop frames in other places. This moves a
// winning run from the ROM it was recorded on to a new one, matching by game-loop pass instead of by frame:
//   node retime.js old.nes new.nes labels.txt        (rewrites replay-1-1.json; keeps it only if it still wins)
const fs = require('fs'), path = require('path'), jsnes = require('jsnes');
const [oldRom, newRom, labelFile] = process.argv.slice(2), REPLAY = path.join(__dirname, 'replay-1-1.json');
const L = {};
for (const l of fs.readFileSync(labelFile, 'utf8').split('\n')) { const m = l.match(/^al ([0-9A-F]+) \._(\S+)/); if (m) L[m[2]] = parseInt(m[1], 16); }
const BUTTON = { a: 'BUTTON_A', b: 'BUTTON_B', start: 'BUTTON_START', right: 'BUTTON_RIGHT', left: 'BUTTON_LEFT', down: 'BUTTON_DOWN' };
function boot(file) {
  const nes = new jsnes.NES({ onFrame() {}, onAudioSample() {} });
  nes.loadROM(fs.readFileSync(file).toString('binary'));
  const held = new Set(), mem = n => nes.cpu.mem[L[n]];
  let passes = 0;
  const frame = keys => {
    for (const [k, b] of Object.entries(BUTTON)) {
      const want = keys.includes(k);
      if (want && !held.has(k)) { nes.buttonDown(1, jsnes.Controller[b]); held.add(k); }
      if (!want && held.has(k)) { nes.buttonUp(1, jsnes.Controller[b]); held.delete(k); }
    }
    const before = mem('loop_cnt'); nes.frame(); passes += (mem('loop_cnt') - before) & 255;
  };
  const idle = n => { for (let i = 0; i < n; i++) frame([]); };     // same start-up as game.js
  idle(60); for (let i = 0; i < 5; i++) frame(['start']); idle(60);
  for (const n of ['cur_lv', 'cur_map', 'base_map', 'start_col']) nes.cpu.mem[L[n]] = 0;
  idle(130); for (let i = 0; i < 60 && mem('lv_w') === 0; i++) idle(1); idle(10);
  passes = 0;
  return { frame, mem, passes: () => passes };
}
const inputs = JSON.parse(fs.readFileSync(REPLAY, 'utf8'));
const a = boot(oldRom), byPass = [];
// the pad is read at the start of a pass, so a pass that takes two frames gets the keys of its first one
for (const keys of inputs) { byPass[a.passes()] ??= keys; a.frame(keys); }
if (a.mem('pstate') !== 2) throw new Error('the recorded run does not win on ' + oldRom);
// Enemies move on odd video frames, so a lag frame in a new place can shift them a pixel. Standing still a few
// frames longer at the start changes that; try waits until one run wins.
for (let wait = 0; wait < 240; wait++) {
  const b = boot(newRom), out = [];
  const play = keys => { b.frame(keys); out.push(keys); };
  for (let i = 0; i < wait; i++) play([]);
  const start = b.passes();
  while (b.passes() - start < byPass.length && b.mem('pstate') !== 2 && b.mem('lives') >= 3) play(byPass[b.passes() - start] || []);
  for (let i = 0; i < 200 && b.mem('pstate') !== 2; i++) play([]);
  if (b.mem('pstate') !== 2) continue;
  fs.writeFileSync(REPLAY, JSON.stringify(out));
  console.log('retimed', inputs.length, '->', out.length, 'frames (start wait ' + wait + '); wins on', newRom);
  process.exit(0);
}
throw new Error('no retimed run wins on ' + newRom);
