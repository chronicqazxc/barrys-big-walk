// Saves the title screen and the ending screen (test/shots/art_title.png, art_ending.png).  Usage: node test/art_screens.js
const path = require('path'), fs = require('fs');
const jsnes = require('C:/Users/chronicqazxc/comfy-tools/nes-test/node_modules/jsnes');
const { PNG } = require('C:/Users/chronicqazxc/comfy-tools/nes-test/node_modules/pngjs');
const H = require('./harness');
function shot(fb, name) {
  const png = new PNG({ width: 256, height: 240 });
  for (let i = 0; i < 256 * 240; i++) { const c = fb[i]; png.data[i*4] = c & 255; png.data[i*4+1] = (c >> 8) & 255; png.data[i*4+2] = (c >> 16) & 255; png.data[i*4+3] = 255; }
  fs.writeFileSync(path.join(__dirname, 'shots', name + '.png'), PNG.sync.write(png));
}
let fb;
const nes = new jsnes.NES({ onFrame: b => { fb = b; }, onAudioSample: () => {} });
nes.loadROM(fs.readFileSync(path.join(__dirname, '..', 'build', 'barrys_big_walk.nes')).toString('binary'));
for (let f = 0; f < 70; f++) nes.frame();
shot(fb, 'art_title');
const g = H.start(31);                       // last stage: let it clear, the ending follows
g.wr('pstate', 2); g.wr('ptimer', 150); g.wr16('timer', 0);
for (let f = 0; f < 300; f++) g.step([]);
g.save('art_ending');
console.log('saved art_title, art_ending');
