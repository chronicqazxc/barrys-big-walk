// drives the real ROM and checks each 1-1 rule:  node test/mechanics.js
const { start } = require('./harness');
let fails = 0;
const ok = (name, cond, info = '') => { if (!cond) fails++; console.log((cond ? 'ok   ' : 'FAIL ') + name + (info ? '  ' + info : '')); };
const put = (g, x, y) => { g.wr16('px', x * 16); g.wr16('py', y * 16); g.wr('vx', 0); g.wr('vy', 0); };
const at = (g, n, i) => g.mem()[g.L[n] + i];
const objs = (g) => [...Array(10).keys()].filter(i => at(g, 'o_t', i)).map(i => ({ i, t: at(g, 'o_t', i), s: at(g, 'o_s', i),
  x: at(g, 'o_x', i * 2) | at(g, 'o_x', i * 2 + 1) << 8, y: at(g, 'o_y', i), base: at(g, 'o_base', i) }));
const [PIGEON, GULL, ROLY, MOLE, POP, TREAT, DUCK, JERKY] = [1, 2, 3, 4, 5, 6, 7, 8];
const jump = (g) => { g.step(['A'], 14); g.step([], 40); };
const calm = (g) => { for (let i = 0; i < 10; i++) g.wr('inv', 200, 0), g.wr('o_t', 0, i); };

{ // mole: comes up from a mailbox when Barry is away, stays in when he is beside it
  const g = start(0, { col: 74 });
  let up = false; for (let i = 0; i < 400; i++) { g.wr('inv', 200); g.step([]); if (objs(g).some(o => o.t === MOLE && o.y < o.base - 8)) { up = true; break; } }
  g.save('mole');
  ok('mole comes out of the mailbox', up);
}
{ // the carrot brick gives eight carrots, then is used up
  const g = start(0, { col: 36 });
  for (let i = 0; i < 11; i++) { calm(g); put(g, 40 * 16 - 4, 192); g.step([], 5); jump(g); }
  ok('carrot brick pays 8 times', g.rd('bones') === 8, 'carrots=' + g.rd('bones'));
}
{ // a bumped brick hops, then is solid and drawn again
  const g = start(0, { col: 36 });
  calm(g); put(g, 38 * 16 - 4, 192); g.step([], 5);
  const row = g.rd('multi_n');
  let n = 0, hop = 0; g.step(['A'], 1); while (n++ < 40 && !g.rd('bk_t')) g.step(['A']);
  g.step(['A'], 3); hop = g.rd('bk_t'); g.save('bump'); g.step([], 40);
  ok('a bumped brick hops and settles', hop > 1 && g.rd('bk_t') === 0, 'bk_t=' + hop);
  g.save('bumped');
}
{ // with the purple bandana the hopping brick is still red, and the bandana stays purple
  const g = start(0, { col: 36 });
  calm(g); g.wr('powered', 2); g.nes.ppu.writeMem(0x3F17, 0x13); put(g, 38 * 16 - 4, 192); g.step([], 5);
  const pal = a => g.nes.ppu.vramMem[a];
  let n = 0; g.step(['A'], 1); while (n++ < 40 && !g.rd('bk_t')) g.step(['A']);
  g.step(['A'], 3); const mid = [pal(0x3F17), pal(0x3F1E)]; g.save('brick_purple'); g.step([], 40);
  ok('purple bandana: the hopping brick stays red', mid[0] === 0x13 && mid[1] === 0x16 && pal(0x3F1E) === 0x17, 'mid=' + mid + ' after=' + pal(0x3F1E));
}
{ // red bandana from the box on screen 2
  const g = start(0, { col: 16 });
  calm(g); put(g, 21 * 16 - 4, 192); g.step([], 5); jump(g);
  for (let i = 0; i < 300 && !g.rd('powered'); i++) { const t = objs(g).find(o => o.t === TREAT); if (t) put(g, t.x - 4, t.y - 8); g.step([]); }
  ok('bandana box gives the bandana', g.rd('powered') === 1);
}
{ // tennis ball: dash, enemies fly, no damage
  const g = start(0, { col: 68 });
  calm(g); put(g, 75 * 16 - 4, 192); g.step([], 5); jump(g);
  let ball; for (let i = 0; i < 60; i++) { g.step([]); ball = objs(g).find(o => o.t === JERKY); if (ball) break; }
  ok('the box releases a tomato', !!ball);
  g.step([], 20); g.save('jerky');
  for (let i = 0; i < 100 && !g.rd16('star'); i++) { const t = objs(g).find(o => o.t === JERKY); if (t) put(g, t.x - 4, t.y); g.step([]); }
  ok('catching it starts the dash', g.rd16('star') > 0, 'frames=' + g.rd16('star'));
  g.wr('inv', 0); g.step([], 2); g.save('dash');
  // put a walking pigeon right in front of him
  const ux = g.rd16('px') >> 4;
  g.wr('o_t', PIGEON, 0); g.wr('o_s', 0, 0); g.wr('o_base', 0, 0); g.wr('o_vx', 255, 0); g.wr('o_vy', 0, 0); g.wr('o_y', 192, 0);
  g.wr('o_x', (ux + 24) & 255, 0); g.wr('o_x', (ux + 24) >> 8, 1);
  g.step(['R'], 20); const e = at(g, 'o_s', 0) === 2 || at(g, 'o_t', 0) === 0;
  ok('dashing into a pigeon knocks it out, Barry unhurt', e && g.rd('ouch') === 0 && g.rd('pstate') === 0 && g.rd('lives') === 3);
  g.step([], 520);
  ok('the dash ends', g.rd16('star') === 0);
}
{ // checkpoint at the phone box
  const g = start(0, { col: 92 });
  calm(g); put(g, 99 * 16, 192); g.step([], 5);
  ok('phone box sets the checkpoint', g.rd('cp_col') === 98, 'cp=' + g.rd('cp_col'));
}
{ // pit: the balloons bring him back, one life less
  const g = start(0, { col: 116 });
  calm(g); g.wr('inv', 0); put(g, 120 * 16 + 12, 192); g.step([], 40); g.save('rescue');
  g.step([], 900);
  ok('pit calls the balloons', g.rd('lives') === 2 && g.rd('pstate') === 0, 'lives=' + g.rd('lives'));
}
{ // secret mailbox: down, carrots, back up further on
  const g = start(0, { col: 84 });
  calm(g); put(g, 89 * 16 + 4, 160); g.step([], 20); g.step(['D'], 3); g.step([], 200);
  ok('DOWN on the third mailbox enters the room', g.rd('cur_map') === 1, 'map=' + g.rd('cur_map'));
  g.step(['R'], 60); g.save('room_walk');
  calm(g); put(g, 12 * 16 + 4, 160); g.step([], 20); g.step(['D'], 3); g.step([], 300);
  ok('the room mailbox brings him back to 1-1', g.rd('cur_map') === 0 && g.rd('pstate') === 0 && (g.rd16('px') >> 4) > 1600, 'map=' + g.rd('cur_map') + ' x=' + (g.rd16('px') >> 4));
  g.save('back');
}
{ // bell from the top of the last stairs, then home
  const g = start(0, { col: 174 });
  calm(g); put(g, 180 * 16 - 4, 96); g.step([], 20);
  g.step(['R'], 12); g.step(['R', 'A'], 16); g.save('bell'); g.step(['R', 'A'], 8); g.step(['R'], 30);
  ok('jumping from the stairs rings the bell', g.rd('rung') === 1);
  g.step([], 60); calm(g);
  for (let i = 0; i < 300 && g.rd('pstate') !== 2; i++) g.step(['R']);
  ok('reaching the doghouse clears the stage', g.rd('pstate') === 2);
  g.step([], 100); g.save('home');
  let n = 0; for (; n < 2000 && g.rd('pstate') === 2; n++) g.step([]);
  g.step([], 120); g.save('clear');
  g.step([], 300); g.save('title');
}
console.log(fails ? fails + ' FAILED' : 'all passed');
process.exit(fails ? 1 : 0);
