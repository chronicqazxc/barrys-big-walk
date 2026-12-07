// CPU time per C function while a bot runs one map.  Usage: node test/profile.js <map id>
const H = require('./harness'), fs = require('fs'), path = require('path');
const id = +process.argv[2];
const g = H.start(id);
const syms = [];
for (const l of fs.readFileSync(path.join(__dirname, '..', 'build', 'labels.txt'), 'utf8').split('\n')) {
  const m = l.match(/^al ([0-9A-F]+) \.(\S+)/); if (m && parseInt(m[1], 16) >= 0x8000 && !m[2].startsWith('L') && !m[2].startsWith('@')) syms.push([parseInt(m[1], 16), m[2]]);
}
syms.sort((a, b) => a[0] - b[0]);
const owner = new Array(0x8000); let j = 0, cur = '?';
for (let a = 0x8000; a < 0x10000; a++) { while (j < syms.length && syms[j][0] <= a) cur = syms[j++][1]; owner[a - 0x8000] = cur; }
const tot = {}; let all = 0; const emu = g.nes.cpu.emulate.bind(g.nes.cpu);
g.nes.cpu.emulate = () => { const pc = (g.nes.cpu.REG_PC + 1) & 0xFFFF; const c = emu(); const n = owner[pc - 0x8000]; tot[n] = (tot[n] || 0) + c; all += c; return c; };
for (let f = 0; f < 1500; f++) {
  g.mem()[g.L.lives] = 5; g.mem()[g.L.inv] = 40;
  if (g.rd('pstate') !== 0) break;
  const keys = ['R']; if (f % 40 < 24) keys.push('A'); g.step(keys);
}
console.log(Object.entries(tot).sort((a, b) => b[1] - a[1]).slice(0, 22).map(([n, c]) => `${(100 * c / all).toFixed(1)}% ${n}`).join('\n'));
