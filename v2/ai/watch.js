// Local preview of the published site (same files as GitHub Pages), for this Mac and the home Wi-Fi:  node watch.js
const http = require('http'), fs = require('fs'), path = require('path'), os = require('os');
const html = 'text/html; charset=utf-8';
const files = {
  '/': ['web/index.html', html],
  '/index.html': ['web/index.html', html],
  '/watch.html': ['web/watch.html', html],
  '/barry.jpg': ['web/barry.jpg', 'image/jpeg'],
  '/replay.json': ['web/replay.json', 'application/json'],
  '/game.nes': ['release/barrys_big_walk.nes', 'application/octet-stream'],
};
const PORT = process.env.PORT || 8091;
http.createServer((req, res) => {
  const p = new URL(req.url, 'http://x').pathname;
  if (!files[p]) { res.writeHead(404); return res.end('Not found'); }
  res.writeHead(200, { 'Content-Type': files[p][1], 'Cache-Control': 'no-store' });
  res.end(fs.readFileSync(path.join(__dirname, '..', files[p][0])));
}).listen(PORT, '0.0.0.0', () => {
  const ips = Object.values(os.networkInterfaces()).flat().filter(a => a && a.family === 'IPv4' && !a.internal).map(a => a.address);
  console.log('Barry site: ' + ['localhost', ...ips].map(h => `http://${h}:${PORT}/`).join('  '));
});
