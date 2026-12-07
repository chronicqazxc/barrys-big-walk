// Loads every map in jsnes, lets a simple invincible bot run it, reports slowdown / progress and saves screenshots.
// Usage: node test/stages.js [map ids...]
const path = require('path'), fs = require('fs');
const H = require('./harness');
const ids = process.argv.slice(2).map(Number);
const list = ids.length ? ids : [...Array(38).keys()];
for (const id of list) {
  const g = H.start(id);
  let lag = 0, frames = 0, maxX = 0, hang = 0, last = g.rd('loop_cnt'), shots = 0;
  for (let f = 0; f < 3600; f++) {
    g.mem()[g.L.lives] = 5; g.mem()[g.L.inv] = 40; g.mem()[g.L.timer] = 250;
    if (g.rd('pstate') !== 0 || g.rd('base_map') !== (id < 34 ? id : 0)) break;
    const keys = ['R']; if (f % 40 < 24) keys.push('A'); if (f % 97 < 2) keys.push('B');
    g.step(keys);
    const lc = g.rd('loop_cnt'); if (lc === last) { lag++; hang++; } else hang = 0; last = lc; frames++;
    const x = g.rd16('px') >> 4;
    if (x > maxX) maxX = x;
    if (f === 20 || (x > 700 + shots * 900 && shots < 2)) { g.save(`m${id}_${f === 20 ? 'a' : 'b' + shots++}`); }
    if (hang > 30) { console.log('HANG in map', id); g.save(`m${id}_hang`); break; }
  }
  console.log(`map ${id} frames=${frames} lag=${(100 * lag / Math.max(1, frames)).toFixed(1)}% maxX=${maxX >> 4}col pstate=${g.rd('pstate')} w=${g.rd('lv_w')}`);
}
