// Game-feel checks: coyote time, jump buffer, air momentum, corner and ledge correction, double stomp.
// Usage: node test/feel.js   (NES_BUILD=<dir> to run another build)
const fs = require('fs'), path = require('path');
const H = require('./harness');
const MT = {};
for (const m of fs.readFileSync(path.join(__dirname, '..', 'build', 'assets.h'), 'utf8').matchAll(/#define (MT_\w+) (\d+)/g)) MT[m[1]] = +m[2];
let fails = 0, n = 0;
function ok(cond, msg) { n++; if (!cond) { fails++; console.log('FAIL', msg); } }
const C = 88, X = C * 16;                       // a flat, calm stretch of 1-1
function setup() {
  const g = H.start(0, { col: 82 });
  for (let i = 0; i < 10; i++) g.wr('o_t', 0, i);
  let q = g.rd16('obj_p'); while (g.mem()[q] !== 255) q += 4; g.wr16('obj_p', q);   // no spawns
  return g;
}
const tile = (g, col, row, v) => { const p = g.L.lv_rows + row * 2; g.mem()[(g.mem()[p] | g.mem()[p + 1] << 8) + col] = v; };
const get = (g, col, row) => { const p = g.L.lv_rows + row * 2; return g.mem()[(g.mem()[p] | g.mem()[p + 1] << 8) + col]; };
function place(g, x, y, vy = 0, ground = 1) { g.wr16('px', x << 4); g.wr16('py', y << 4); g.wr('vx', 0); g.wr('vy', vy); g.wr('on_ground', ground); }
const x = g => g.rd16('px') >> 4, y = g => g.rd16('py') >> 4, s8 = v => v << 24 >> 24;
const vx = g => s8(g.rd('vx')), vy = g => s8(g.rd('vy'));

{ // coyote time: a press just after walking off a ledge still jumps
  const g = setup(); for (let c = C + 2; c < C + 10; c++) { tile(g, c, 11, MT.MT_SKY); tile(g, c, 12, MT.MT_SKY); }
  place(g, X, 192); g.step([], 10);
  for (let f = 0; f < 120 && g.rd('on_ground'); f++) g.step(['R']);
  g.step(['R'], 2); g.step(['R', 'A'], 3);
  ok(vy(g) < 0, `coyote jump (vy=${vy(g)})`);
}
{ // jump buffer: a press just before landing jumps on touchdown
  const g = setup(); place(g, X, 150, 0, 0);
  for (let f = 0; f < 60 && y(g) < 184; f++) g.step([]);
  let jumped = false; for (let f = 0; f < 10; f++) { g.step(['A']); if (vy(g) < -40) jumped = true; }
  ok(jumped, 'buffered jump');
}
{ // air momentum: letting go of B in the air keeps the running speed
  const g = setup(); place(g, X - 80, 192); g.step([], 5);
  g.step(['R', 'B'], 60); g.step(['R', 'B', 'A'], 4); g.step(['R', 'A'], 14);
  ok(vx(g) >= 38 && !g.rd('on_ground'), `momentum kept (vx=${vx(g)})`);
}
for (const [name, t] of [['stone', MT.MT_STONE], ['box', MT.MT_BOXB]]) { // head clips a corner by 3 px
  const g = setup(); tile(g, C + 1, 8, t); place(g, X + 2, 192); g.step([], 5);
  let top = 999; for (let f = 0; f < 40; f++) { g.step(['A']); top = Math.min(top, y(g)); }
  if (name === 'stone') ok(top < 150 && x(g) < X + 2, `corner correction (top=${top}, moved ${x(g) - X - 2})`);
  else ok(get(g, C + 1, 8) === MT.MT_USED, 'a clipped question box is still hit');
}
{ // ledge assist: feet 4 px under the top of a step
  const g = setup(); for (let c = C + 2; c < C + 8; c++) tile(g, c, 10, MT.MT_STONE);
  g.step([], 5); place(g, (C + 2) * 16 - 20, 180, 8, 0); g.wr('vx', 24);
  g.step(['R'], 16);
  ok(y(g) === 176 && g.rd('on_ground') && x(g) > (C + 2) * 16 - 16, `ledge assist (x=${x(g) - (C + 2) * 16} y=${y(g)})`);
}
{ // two enemies under him: both are stomped, no hurt
  const g = setup(); g.step([], 5); place(g, X, 166, 24, 0);
  [-4, 12].forEach((d, i) => { g.wr('o_t', 1, i); g.wr('o_x', (X + d) & 255, i * 2); g.wr('o_x', (X + d) >> 8, i * 2 + 1); g.wr('o_y', 192, i); g.wr('o_base', 0, i); g.wr('o_vx', -1, i); g.wr('o_s', 0, i); });
  g.step([], 14);
  const squashed = [0, 1].filter(i => g.mem()[g.L.o_s + i] === 1).length;
  ok(squashed === 2 && !g.rd('ouch') && !g.rd('dazed'), `double stomp (${squashed} squashed, ouch=${g.rd('ouch')} dazed=${g.rd('dazed')})`);
}
// ---- inertia and friction (a long clear runway, Barry on flat ground)
function runway() {
  const g = setup(); for (let c = C - 10; c < C + 40; c++) for (let r = 0; r < 11; r++) tile(g, c, r, MT.MT_SKY);
  place(g, X - 90, 192); g.step([], 5); return g;
}
const framesUntil = (g, keys, pred) => { let f = 0; while (!pred() && f < 200) { g.step(keys); f++; } return f; };
for (const [name, keys, top, loF, hiF] of [['walk', ['R'], 25, 34, 46], ['run', ['R', 'B'], 40, 38, 52]]) {
  const g = runway(); const up = framesUntil(g, keys, () => vx(g) >= top);
  const x0 = x(g); const slide = framesUntil(g, [], () => vx(g) === 0);
  console.log(`${name}: top speed after ${up} frames, slides ${x(g) - x0} px in ${slide} frames when let go`);
  ok(up >= loF && up <= hiF && slide >= top * 0.7 && slide <= top, `${name} inertia (up=${up} slide=${slide})`);
}
{ // skid: keeps facing the old way until the speed is gone, then turns
  const g = runway(); g.step(['R', 'B'], 60); const x0 = x(g);
  g.step(['L', 'B'], 3); g.step([], 1); const mid = g.rd('facing'); g.step(['L', 'B'], 2);
  ok(mid === 0 && g.rd('skid') === 1, `skidding (facing=${mid} skid=${g.rd('skid')})`);
  const f = 5 + framesUntil(g, ['L', 'B'], () => vx(g) <= 0); const far = x(g) - x0; g.step(['L', 'B'], 3);
  console.log(`skid: ${f} frames and ${far} px before he turns`);
  ok(f >= 18 && f <= 30 && g.rd('facing') === 1 && vx(g) < 0, `skid turn (frames=${f} facing=${g.rd('facing')})`);
}
{ // letting go of B keeps the running speed for 10 frames (time to bark), then he slows to a walk
  const g = runway(); g.step(['R', 'B'], 60); g.step(['R'], 9); const held = vx(g);
  g.step(['R'], 40);
  ok(held === 40 && vx(g) === 25, `run timer (after 9 frames ${held}, later ${vx(g)})`);
}
{ // in the air the pull is halved and nothing slows him
  const g = runway(); g.step(['R', 'B'], 60); g.step(['R', 'B', 'A'], 2); g.step(['A'], 10); const kept = vx(g);
  g.step(['L', 'A'], 10); const air = 40 - vx(g);
  const g2 = runway(); g2.step(['R', 'B'], 60); g2.step(['L', 'B'], 10); const ground = 40 - vx(g2);
  ok(kept === 40 && air * 2 <= ground + 3 && air > 4, `air control (kept=${kept} air=${air} ground=${ground})`);
}
// ---- jump numbers (printed, so level limits can be compared)
for (const [name, keys, warm] of [['standing', [], 0], ['walking', ['R'], 30], ['running', ['R', 'B'], 62]]) {
  const g = setup(); for (let c = C; c < C + 40; c++) for (let r = 0; r < 11; r++) tile(g, c, r, MT.MT_SKY);
  place(g, X - 90, 192); g.step([], 5); g.step(keys, warm);
  const x0 = x(g); let top = 192, air = 0;
  for (let f = 0; f < 90; f++) { g.step([...keys, 'A']); top = Math.min(top, y(g)); if (!g.rd('on_ground')) air++; else if (air) break; }
  console.log(`${name}: height ${192 - top} px, air ${air} frames, distance ${x(g) - x0} px`);
  if (name === 'running') g.save('feel_run');
}
{ const g = setup(); place(g, X - 90, 192); g.step([], 5); g.step(['R', 'B'], 60); g.step(['L', 'B'], 5); g.save('feel_skid'); }
console.log(`${n - fails}/${n} checks passed`);
