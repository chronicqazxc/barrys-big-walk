// Art change safety check: loads every map in jsnes and compares, cell by cell, the collision flag and the logic
// metatile id the running game sees (work RAM map + the metatile tables read from CHR-ROM) with
// build/collision_ref.json (written by gen_assets from the level data).  Also saves a screenshot of every map at
// the review camera column.  Usage: node test/art_check.js [map ids...]
const path = require('path'), fs = require('fs');
const H = require('./harness');
const ref = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'build', 'collision_ref.json'), 'utf8'));
const NAMES = [...Array(32).keys()].map(i => `${(i >> 2) + 1}-${(i & 3) + 1}`).concat(['8-4b', '8-4c', 'room1', 'room2', 'room3', 'room4']);
const CAM = { '1-1': 44, '1-2': 140, '1-3': 94, '1-4': 108, '2-1': 104, '2-2': 40, '2-3': 40, '2-4': 120, '3-1': 104, '3-2': 40,
  '3-3': 18, '3-4': 126, '4-1': 50, '4-2': 140, '4-3': 100, '4-4': 140, '5-1': 30, '5-2': 40, '5-3': 46, '5-4': 134, '6-1': 120,
  '6-2': 100, '6-3': 100, '6-4': 140, '7-1': 48, '7-2': 40, '7-3': 48, '7-4': 168, '8-1': 84, '8-2': 54, '8-3': 116, '8-4': 0,
  '8-4b': 22, '8-4c': 40 };
const ids = process.argv.slice(2).map(Number);
let bad = 0;
for (const id of (ids.length ? ids : [...Array(ref.length).keys()])) {
  const name = NAMES[id];
  const g = H.start(id, { col: CAM[name] || 0 });
  const mem = g.mem();
  const w = g.rd('lv_w');
  const map = g.rd16('lv_map');
  const r = ref[id];
  let diff = 0, first = '';
  if (w !== r.w) { diff++; first = `width ${w} vs ${r.w}`; }
  for (let row = 0; row < 13 && !diff; row++) for (let c = 0; c < w; c++) {
    const t = mem[map + row * w + c];
    const solid = mem[0x7000 + 5 * 128 + t];
    const want = r.logic[row][c];
    if (solid !== r.solid[row][c] || (want >= 0 && t !== want) || (want < 0 && t < 13 && t !== 0 && t !== 1)) {
      diff++; if (!first) first = `row ${row} col ${c} tile ${t} solid ${solid} want solid ${r.solid[row][c]} logic ${want}`;
    }
  }
  for (let f = 0; f < 80 && ((g.rd('frame_cnt') >> 3) & 7) !== 1; f++) g.step([]);   // not in the box-blink phase
  g.save(`art_${name}`);
  if (diff) bad++;
  console.log(`${name.padEnd(6)} ${diff ? 'DIFF ' + diff + ' ' + first : 'ok'}`);
}
console.log(bad ? `${bad} maps differ` : 'all maps: collision and logic ids unchanged');
process.exit(bad ? 1 : 0);
