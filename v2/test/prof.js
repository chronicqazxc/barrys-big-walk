// where the CPU time goes while walking a busy stretch:  node test/prof.js [col]
const fs = require('fs');
const { start } = require('./harness');
const g = start(0, { col: +process.argv[2] || 36 });
const labs = [];
for (const l of fs.readFileSync(__dirname + '/../build/labels.txt', 'utf8').split('\n')) {
  const m = l.match(/^al ([0-9A-F]+) \.(\S+)/); if (m && parseInt(m[1], 16) >= 0x8000 && !/^@|^L[0-9A-F]{4}$/.test(m[2])) labs.push([parseInt(m[1], 16), m[2]]);
}
labs.sort((a, b) => a[0] - b[0]);
const tot = {}; let all = 0;
const cpu = g.nes.cpu, em = cpu.emulate.bind(cpu);
cpu.emulate = () => { const pc = (cpu.REG_PC + 1) & 0xFFFF; const c = em(); let lo = 0, hi = labs.length; while (lo < hi) { const m = (lo + hi) >> 1; if (labs[m][0] <= pc) lo = m + 1; else hi = m; } const n = lo ? labs[lo - 1][1] : '?'; tot[n] = (tot[n] || 0) + c; all += c; return c; };
for (let f = 0; f < 120; f++) { g.wr('inv', 200); g.step(f % 50 < 22 ? ['R', 'B', 'A'] : ['R', 'B']); }
for (const [n, c] of Object.entries(tot).sort((a, b) => b[1] - a[1]).slice(0, 22)) console.log((100 * c / all).toFixed(1).padStart(5), n);
