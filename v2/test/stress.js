// all 10 object slots filled with one enemy type, standing still in view; counts late frames:  node test/stress.js [type]
const { start } = require('./harness');
const type = +process.argv[2] || 3, N = +process.argv[3] || 10;
for (const col of [30, 100]) {
  const g = start(0, { col }); const m = g.mem(), L = g.L;
  let late = 0, last = g.rd('loop_cnt');
  for (let f = 0; f < 240; f++) {
    g.wr('inv', 200);
    const cam = g.rd16('cam_x');
    for (let i = 0; i < 10; i++) { m[L.o_t + i] = i < N ? type : 0; m[L.o_x + 2 * i] = (cam + 20 + i * 22) & 255; m[L.o_x + 2 * i + 1] = (cam + 20 + i * 22) >> 8; m[L.o_y + i] = 150; m[L.o_s + i] = 0; }
    g.step(['R']);
    const c = g.rd('loop_cnt'); if (c === last) late++; last = c;
  }
  console.log('type', type, 'col', col, 'late frames', late, 'of 240');
}
