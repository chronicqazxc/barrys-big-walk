// screenshots along 1-1 and of the secret room:  node test/shots.js
const { start } = require('./harness');
for (const col of [0, 36, 46, 66, 80, 96, 144, 172]) {
  const g = start(0, { col });
  g.step([], 100);
  g.save('c' + col);
  console.log(col, 'px', g.rd16('px') >> 4, 'lives', g.rd('lives'), 'pstate', g.rd('pstate'), 'lv_w', g.rd('lv_w'));
}
const r = start(1); r.step([], 100); r.save('room');
