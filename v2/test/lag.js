// counts frames where the game logic did not finish in time (the game runs in slow motion there):  node test/lag.js
const { start } = require(require('path').join(process.env.GAME || __dirname + '/..', 'test/harness'));
let total = 0, lag = 0; const where = {};
for (let col0 = 0; col0 < 180; col0 += 12) {
  const g = start(0, { col: col0 });
  let last = g.rd('loop_cnt'), prevCam = 0, miss = 0, n = 0, objs = 0;
  for (let f = 0; f < 240; f++) {
    g.wr('inv', 200);
    g.step(f % 50 < 22 ? ['R', 'B', 'A'] : ['R', 'B']);
    if (g.rd('pstate') !== 0) { last = g.rd('loop_cnt'); continue; }
    const c = g.rd('loop_cnt'); n++;
    if (c === last) { miss++; let k = 0; for (let i = 0; i < 10; i++) if (g.mem()[g.L.o_t + i]) k++; objs += k; }
    last = c;
  }
  total += n; lag += miss;
  console.log('from col', String(col0).padStart(3), 'frames', n, 'late', miss, miss ? 'avg objects ' + (objs / miss).toFixed(1) : '');
}
console.log('late frames: ' + lag + ' of ' + total + ' (' + (100 * lag / total).toFixed(1) + '%)');
