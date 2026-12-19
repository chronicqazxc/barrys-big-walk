// CPU profile with all 10 slots filled by one enemy type:  node test/prof_stress.js [type] [n]
const fs = require('fs');
const { start } = require('./harness');
const type = +process.argv[2] || 3, N = +process.argv[3] || 10;
const g = start(0, { col: 30 }); const m = g.mem(), L = g.L;
const labs = [];
for (const l of fs.readFileSync(__dirname + '/../build/labels.txt', 'utf8').split('\n')) {
  const mm = l.match(/^al ([0-9A-F]+) \.(\S+)/); if (mm && parseInt(mm[1], 16) >= 0x8000 && !/^@|^L[0-9A-F]{4}$/.test(mm[2])) labs.push([parseInt(mm[1], 16), mm[2]]);
}
labs.sort((a, b) => a[0] - b[0]);
const tot = {}; let all = 0;
const cpu = g.nes.cpu, em = cpu.emulate.bind(cpu);
cpu.emulate = () => { const pc = (cpu.REG_PC + 1) & 0xFFFF; const c = em(); let lo = 0, hi = labs.length; while (lo < hi) { const q = (lo + hi) >> 1; if (labs[q][0] <= pc) lo = q + 1; else hi = q; } const n = lo ? labs[lo - 1][1] : '?'; tot[n] = (tot[n] || 0) + c; all += c; return c; };
for (let f = 0; f < 120; f++) {
  g.wr('inv', 200); const cam = g.rd16('cam_x');
  for (let i = 0; i < 10; i++) { m[L.o_t + i] = i < N ? type : 0; m[L.o_x + 2 * i] = (cam + 20 + i * 22) & 255; m[L.o_x + 2 * i + 1] = (cam + 20 + i * 22) >> 8; m[L.o_y + i] = 150; m[L.o_s + i] = 0; }
  g.step(['R']);
}
console.log('cycles/frame', Math.round(all / 120), '(a frame has ~29780)');
for (const [n, c] of Object.entries(tot).sort((a, b) => b[1] - a[1]).slice(0, 14)) console.log((100 * c / all).toFixed(1).padStart(5), n);
