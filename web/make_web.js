// Builds web/barrys_big_walk.html: one self-contained file (jsnes + ROM inlined)
// that starts the game on open and has on-screen buttons for iPad/iPhone.
// Usage: node web/make_web.js   (run from anywhere; paths are relative to this file)
const fs = require('fs');
const path = require('path');

const root = path.join(__dirname, '..');
const romPath = path.join(root, 'build', 'barrys_big_walk.nes');
// Set JSNES_PATH to your jsnes dist file (npm i jsnes).
const jsnesPath = process.env.JSNES_PATH || 'C:/Users/chronicqazxc/comfy-tools/nes-test/node_modules/jsnes/dist/jsnes.min.js';
const templatePath = path.join(__dirname, 'player.template.html');
const outPath = path.join(__dirname, 'barrys_big_walk.html');

const rom = fs.readFileSync(romPath);
if (rom.length !== 262160) console.warn('warning: ROM size ' + rom.length + ' (expected 262160)');
const romB64 = rom.toString('base64');
const jsnes = fs.readFileSync(jsnesPath, 'utf8');
if (/<\/script/i.test(jsnes)) throw new Error('jsnes contains </script>; cannot inline');
const template = fs.readFileSync(templatePath, 'utf8');

// Function replacements: a plain string would expand $-patterns inside jsnes.
let html = template.replace('/*JSNES*/', () => jsnes);
html = html.replace('__ROM_B64__', () => romB64);
fs.writeFileSync(outPath, html);
console.log('wrote ' + outPath + ' (' + html.length + ' bytes)');
