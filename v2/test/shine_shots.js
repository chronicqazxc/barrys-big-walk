const { start } = require('./harness');
for (const col of [40, 76, 105, 143]) { const g = start(0, { col }); g.step([], 80); g.save('sh' + col); }
