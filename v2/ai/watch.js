// Page that replays the AI's winning 1-1 run, for this Mac and the home Wi-Fi:  node watch.js
const http = require('http'), fs = require('fs'), path = require('path'), os = require('os');
const files = {
  '/': ['watch.html', 'text/html; charset=utf-8'],
  '/jsnes.js': ['node_modules/jsnes/dist/jsnes.min.js', 'text/javascript'],
  '/game.nes': ['build/barrys_big_walk.nes', 'application/octet-stream'],   // ./build.sh: current source + published graphics
  '/inputs.json': ['replay-1-1.json', 'application/json'],
};
const PORT = process.env.PORT || 8091;
http.createServer((req, res) => {
  const p = new URL(req.url, 'http://x').pathname;
  const send = (type, data) => { res.writeHead(200, { 'Content-Type': type, 'Cache-Control': 'no-store' }); res.end(data); };
  if (p === '/labels.txt') return send('text/plain', fs.readFileSync(path.join(__dirname, 'build', 'labels.txt')));
  if (!files[p]) { res.writeHead(404); return res.end('Not found'); }
  send(files[p][1], fs.readFileSync(path.join(__dirname, files[p][0])));
}).listen(PORT, '0.0.0.0', () => {
  const ips = Object.values(os.networkInterfaces()).flat().filter(a => a && a.family === 'IPv4' && !a.internal).map(a => a.address);
  console.log('Watch the AI: ' + ['localhost', ...ips].map(h => `http://${h}:${PORT}/`).join('  '));
});
