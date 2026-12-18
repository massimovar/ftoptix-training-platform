/**
 * FT Optix Training Quiz — Server
 * Serves static files + score API + SSE leaderboard
 * Zero dependencies (uses Node.js built-in http module)
 */
const http = require('http');
const fs = require('fs');
const path = require('path');

// Browser files and question banks live beside this server folder, not inside it.
const RUNTIME_DIR = path.resolve(__dirname, '..', 'runtime');
const QUESTION_BANKS_DIR = path.resolve(__dirname, '..', 'question-banks');

const PORT = Number(process.env.PORT || 8000);
if (!Number.isInteger(PORT) || PORT < 1 || PORT > 65535) {
  console.error('PORT must be an integer between 1 and 65535.');
  process.exit(1);
}

// In-memory only (lost on restart): { player, day, score, total, percent, timestamp }
let scores = [];
const sseClients = new Set();

const MIME = {
  '.html': 'text/html',
  '.css': 'text/css',
  '.js': 'application/javascript',
  '.json': 'application/json',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.ico': 'image/x-icon',
};

// Admin-only actions (reset, shutdown) are allowed from this machine only.
function isLocalhost(req) {
  const ip = req.socket.remoteAddress;
  return ip === '127.0.0.1' || ip === '::1' || ip === '::ffff:127.0.0.1';
}

function send(res, status, body, headers) {
  res.writeHead(status, headers);
  res.end(body);
}

function sendJson(res, status, body) {
  send(res, status, JSON.stringify(body), { 'Content-Type': 'application/json' });
}

const server = http.createServer((req, res) => {
  const { method } = req;
  const { pathname } = new URL(req.url, `http://localhost:${PORT}`);
  const route = `${method} ${pathname}`;
  console.log(`  [${new Date().toLocaleTimeString()}] ${route}`);

  // CORS headers (for local dev)
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, DELETE, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');

  if (method === 'OPTIONS') return send(res, 204);
  if ((route === 'DELETE /api/scores' || route === 'POST /api/shutdown') && !isLocalhost(req)) {
    return send(res, 403, 'Forbidden');
  }
  switch (route) {
    case 'POST /api/scores': return handlePostScore(req, res);
    case 'GET /api/scores': return sendJson(res, 200, scores);
    case 'GET /api/scores/stream': return handleSSE(req, res);
    case 'GET /api/is-admin': return sendJson(res, 200, { admin: isLocalhost(req) });
    case 'DELETE /api/scores':
      scores = [];
      broadcastSSE({ type: 'reset' });
      return sendJson(res, 200, { ok: true, message: 'Scores cleared' });
    case 'POST /api/shutdown':
      sendJson(res, 200, { ok: true, message: 'Server shutting down' });
      console.log('\n  Server stopped by user.\n');
      setTimeout(() => process.exit(0), 300);
      return;
  }

  // --- Static files (the quiz engine requests /data/dayN.json: serve it from the question-banks folder) ---
  const filePath = path.normalize(pathname === '/' ? '/index.html' : pathname);
  const isBank = /^[\/\\]data[\/\\]/.test(filePath);
  const baseDir = isBank ? QUESTION_BANKS_DIR : RUNTIME_DIR;
  const fullPath = path.join(baseDir, isBank ? filePath.slice('/data'.length) : filePath);
  // Prevent directory traversal: never serve anything outside the served directory
  if (!fullPath.startsWith(baseDir + path.sep)) return send(res, 403, 'Forbidden');

  fs.readFile(fullPath, (err, data) => {
    if (err) return send(res, 404, 'Not found', { 'Content-Type': 'text/plain' });
    send(res, 200, data, {
      'Content-Type': MIME[path.extname(fullPath).toLowerCase()] || 'application/octet-stream',
      'Cache-Control': 'no-cache, no-store, must-revalidate',
    });
  });
});

function handlePostScore(req, res) {
  let body = '';
  req.on('data', chunk => { body += chunk; });
  req.on('end', () => {
    try {
      const { player, day, score, total } = JSON.parse(body);
      if (!player || !day || score === undefined || !total) {
        return sendJson(res, 400, { error: 'Missing fields: player, day, score, total' });
      }
      const [dayNumber, scoreNumber, totalNumber] = [day, score, total].map(value => parseInt(value, 10));
      const entry = {
        player: String(player).slice(0, 50).replace(/[<>"'&]/g, ''),
        day: dayNumber,
        score: scoreNumber,
        total: totalNumber,
        percent: Math.round((scoreNumber / totalNumber) * 100),
        timestamp: new Date().toISOString(),
      };
      scores.push(entry);
      broadcastSSE({ type: 'new-score', data: entry });
      sendJson(res, 201, { ok: true, entry });
    } catch (e) {
      sendJson(res, 400, { error: 'Invalid JSON' });
    }
  });
}

function handleSSE(req, res) {
  res.writeHead(200, {
    'Content-Type': 'text/event-stream',
    'Cache-Control': 'no-cache',
    'Connection': 'keep-alive',
  });
  // Send current state immediately
  res.write(`data: ${JSON.stringify({ type: 'init', data: scores })}\n\n`);
  sseClients.add(res);
  req.on('close', () => sseClients.delete(res));
}

function broadcastSSE(message) {
  const payload = `data: ${JSON.stringify(message)}\n\n`;
  sseClients.forEach(client => client.write(payload));
}

// --- Start ---
server.on('error', error => {
  console.error(error.code === 'EADDRINUSE'
    ? `Port ${PORT} is already in use. Choose another PORT or stop your own quiz server.`
    : `Could not start quiz server: ${error.message}`);
  process.exitCode = 1;
});

server.listen(PORT, '0.0.0.0', () => {
  console.log(`\n  🎯 FT Optix Training Quiz Server`);
  console.log(`  ─────────────────────────────────`);
  console.log(`  Local:       http://localhost:${PORT}`);
  console.log(`  Leaderboard: http://localhost:${PORT}/leaderboard.html`);
  console.log(`\n  Share your IP with participants!`);
  console.log(`  Press Ctrl+C to stop.\n`);
});
