// Whole-level strip of a map as the game draws it: one screenshot per 13 columns, stitched side by side.
// Usage: node test/art_strip.js <map id> [<map id> ...]  ->  test/shots/strip_<id>.png
const path = require('path'), fs = require('fs');
const { PNG } = require('C:/Users/chronicqazxc/comfy-tools/nes-test/node_modules/pngjs');
const H = require('./harness');
for (const id of process.argv.slice(2).map(Number)) {
  let g = H.start(id), w = g.rd('lv_w');
  const strip = new PNG({ width: w * 16, height: 200 });
  for (let col = 0; col < w; col += 13) {
    if (col) g = H.start(id, { col });
    for (let f = 0; f < 80 && ((g.rd('frame_cnt') >> 3) & 7) !== 1; f++) g.step([]);
    const cam = g.rd16('cam_x') !== undefined ? g.rd16('cam_x') : col * 16;
    g.save('_tmp');
    const shot = PNG.sync.read(fs.readFileSync(path.join(__dirname, 'shots', '_tmp.png')));
    const x0 = Math.max(0, Math.min(cam, w * 16 - 256));
    for (let y = 0; y < 200; y++) for (let x = (col ? 8 : 0); x < 240; x++) {   // left 8 px masked, right edge not streamed yet
      const X = x0 + x; if (X >= w * 16) continue;
      const s = ((y + 32) * 256 + x) * 4, d = (y * w * 16 + X) * 4;
      for (let k = 0; k < 4; k++) strip.data[d + k] = shot.data[s + k];
    }
  }
  fs.writeFileSync(path.join(__dirname, 'shots', `strip_${id}.png`), PNG.sync.write(strip));
  console.log('strip', id, 'width', w);
}
