#!/usr/bin/env node
/**
 * Lightweight local server for CheckForge with atomic JSON disk persistence.
 * Zero external dependencies (Node.js 18+ stdlib).
 */

import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { exec } from 'node:child_process';

function parseArgs(argv) {
  const args = { port: 0, noOpen: false };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--port') args.port = Number(argv[++i]) || 0;
    else if (a === '--state') args.state = argv[++i];
    else if (a === '--no-open') args.noOpen = true;
    else if (!a.startsWith('-') && !args.htmlFile) args.htmlFile = a;
  }
  return args;
}

function openBrowser(url) {
  const cmd =
    process.platform === 'win32'
      ? `start "" "${url}"`
      : process.platform === 'darwin'
      ? `open "${url}"`
      : `xdg-open "${url}"`;
  exec(cmd);
}

const args = parseArgs(process.argv.slice(2));
if (!args.htmlFile) {
  console.error('Usage: node serve_checklist.mjs <checklist.html> [--port 8765] [--state path.json] [--no-open]');
  process.exit(1);
}

const htmlPath = path.resolve(args.htmlFile);
if (!fs.existsSync(htmlPath)) {
  console.error(`Error: file not found: ${htmlPath}`);
  process.exit(1);
}

const stem = path.basename(htmlPath, path.extname(htmlPath));
const statePath = args.state
  ? path.resolve(args.state)
  : path.join(path.dirname(htmlPath), `${stem}_state.json`);
const assetsDir = path.join(path.dirname(statePath), `${stem}_assets`);

const MIME_BY_EXT = {
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.webp': 'image/webp',
  '.gif': 'image/gif',
};

const server = http.createServer((req, res) => {
  const urlPath = (req.url || '/').split('?')[0];

  if (req.method === 'GET' && (urlPath === '/' || urlPath === '/index.html')) {
    try {
      const data = fs.readFileSync(htmlPath);
      res.writeHead(200, {
        'Content-Type': 'text/html; charset=utf-8',
        'Cache-Control': 'no-store',
      });
      res.end(data);
    } catch (err) {
      res.writeHead(500, { 'Content-Type': 'text/plain; charset=utf-8' });
      res.end(String(err));
    }
    return;
  }

  if (req.method === 'GET' && urlPath.startsWith('/assets/')) {
    const fileName = path.basename(decodeURIComponent(urlPath.slice('/assets/'.length)));
    const targetPath = path.join(assetsDir, fileName);
    if (!fs.existsSync(targetPath)) {
      res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' });
      res.end('Not Found');
      return;
    }
    const ext = path.extname(fileName).toLowerCase();
    res.writeHead(200, {
      'Content-Type': MIME_BY_EXT[ext] || 'application/octet-stream',
      'Cache-Control': 'no-store',
    });
    res.end(fs.readFileSync(targetPath));
    return;
  }

  if (req.method === 'GET' && urlPath === '/state') {
    const data = fs.existsSync(statePath) ? fs.readFileSync(statePath) : Buffer.from('{}');
    res.writeHead(200, {
      'Content-Type': 'application/json; charset=utf-8',
      'Cache-Control': 'no-store',
    });
    res.end(data);
    return;
  }

  if (req.method === 'POST' && urlPath === '/upload') {
    const chunks = [];
    req.on('data', chunk => chunks.push(chunk));
    req.on('end', () => {
      try {
        const body = JSON.parse(Buffer.concat(chunks).toString('utf8'));
        const dataUrl = String(body.dataUrl || '');
        const match = dataUrl.match(/^data:image\/([a-zA-Z0-9+.-]+);base64,(.+)$/);
        if (!match) throw new Error('Invalid image dataUrl');
        let ext = match[1].toLowerCase().replace('jpeg', 'jpg');
        if (!['png', 'jpg', 'webp', 'gif'].includes(ext)) ext = 'png';
        const safeItem = String(body.itemId || 'item').replace(/[^a-zA-Z0-9_-]/g, '');
        const fileName = `${safeItem}_${Date.now()}_${Math.floor(Math.random() * 1000)}.${ext}`;
        fs.mkdirSync(assetsDir, { recursive: true });
        const targetPath = path.join(assetsDir, fileName);
        fs.writeFileSync(targetPath, Buffer.from(match[2], 'base64'));
        res.writeHead(200, { 'Content-Type': 'application/json; charset=utf-8' });
        res.end(JSON.stringify({
          ok: true,
          url: `/assets/${encodeURIComponent(fileName)}`,
          name: body.name || fileName,
          filePath: targetPath,
        }));
      } catch (err) {
        res.writeHead(400, { 'Content-Type': 'application/json; charset=utf-8' });
        res.end(JSON.stringify({ ok: false, error: String(err) }));
      }
    });
    return;
  }

  if (req.method === 'POST' && urlPath === '/state') {
    const chunks = [];
    req.on('data', chunk => chunks.push(chunk));
    req.on('end', () => {
      try {
        const raw = Buffer.concat(chunks).toString('utf8');
        const parsed = JSON.parse(raw);
        const pretty = JSON.stringify(parsed, null, 2);
        const tmpPath = `${statePath}.tmp`;
        fs.writeFileSync(tmpPath, pretty, 'utf8');
        fs.renameSync(tmpPath, statePath);
        res.writeHead(200, { 'Content-Type': 'application/json; charset=utf-8' });
        res.end('{"ok":true}');
      } catch (err) {
        res.writeHead(400, { 'Content-Type': 'application/json; charset=utf-8' });
        res.end(JSON.stringify({ ok: false, error: String(err) }));
      }
    });
    return;
  }

  res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' });
  res.end('Not Found');
});

server.listen(args.port, '127.0.0.1', () => {
  const addr = server.address();
  const url = `http://127.0.0.1:${addr.port}/`;
  console.log(`CheckForge server running at ${url}`);
  console.log(`State file: ${statePath}`);
  console.log('Press Ctrl+C to stop.');
  if (!args.noOpen) openBrowser(url);
});
