// Serves the game to the home network (same Wi-Fi), simulate-all style.
//   node web/serve.js          -> http://<this PC's IP>:8080/
// /game.nes is always the current build/barrys_big_walk.nes (no rebuild step, no caching).
// offline.html is the older single-file jsnes version (make_web.js).
const http = require('http');
const fs = require('fs');
const path = require('path');
const os = require('os');

const WEB = __dirname;
const ROM = path.join(__dirname, '..', 'build', 'barrys_big_walk.nes');
const PORT = process.env.PORT || 8080;
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.nes': 'application/octet-stream', '.jpg': 'image/jpeg' };
const ROUTES = { '/': 'index.html', '/index.html': 'index.html', '/offline.html': 'barrys_big_walk.html', '/game.nes': ROM, '/barry.jpg': 'barry.jpg' };

http.createServer((req, res) => {
  const p = new URL(req.url, 'http://x').pathname;
  const target = ROUTES[p];
  if (!target) { res.writeHead(404); return res.end('Not found'); }
  const file = path.isAbsolute(target) ? target : path.join(WEB, target);
  fs.readFile(file, (err, data) => {
    if (err) { res.writeHead(500); return res.end('Cannot read ' + path.basename(file)); }
    res.writeHead(200, {
      'Content-Type': TYPES[path.extname(file)] || 'application/octet-stream',
      'Cache-Control': 'no-store',
    });
    res.end(data);
  });
}).listen(PORT, '0.0.0.0', () => {
  const ips = Object.values(os.networkInterfaces()).flat()
    .filter(a => a && a.family === 'IPv4' && !a.internal).map(a => a.address);
  console.log('Barry game on: ' + ips.map(ip => `http://${ip}:${PORT}/`).join('  '));
});
