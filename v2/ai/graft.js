// The portrait photo is not in this repo, so the AI build has a blank title picture. Take the graphics (CHR) and the
// title palette from the published ROM and keep the freshly built program (PRG):  node graft.js built.nes labels.txt
const fs = require('fs'), path = require('path');
const [romFile, labelFile] = process.argv.slice(2);
const rom = fs.readFileSync(romFile), rel = fs.readFileSync(path.join(__dirname, '..', 'release', 'barrys_big_walk.nes'));
const PRG = 16 + rom[4] * 16384;                              // end of the program in the file
if (rel.length !== rom.length || rel[4] !== rom[4]) throw new Error('release ROM has a different layout');
const addr = parseInt(fs.readFileSync(labelFile, 'utf8').match(/^al ([0-9A-F]+) \._title_pal$/m)[1], 16);
const at = PRG - (0x10000 - addr), LEN = 16;                  // title_pal is in the last (fixed) banks
const near = [];
for (let i = 16; i <= PRG - LEN; i++) {
  let diff = 0;
  for (let k = 0; k < LEN && diff <= 2; k++) if (rom[at + k] !== rel[i + k]) diff++;
  if (diff <= 2) near.push(i);
}
if (near.length !== 1) throw new Error('title palette not found in the release ROM (' + near.length + ' matches)');
rel.copy(rom, at, near[0], near[0] + LEN);
rel.copy(rom, PRG, PRG);                                      // all the graphics
fs.writeFileSync(romFile, rom);
