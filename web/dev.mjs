// Local preview that runs the real middleware:  SITE_PASSWORD=test node dev.mjs
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { basename, extname, join, normalize } from 'node:path';
import middleware from './middleware.js';

const root = new URL('./public', import.meta.url).pathname,
  port = Number(process.env.PORT ?? 4173);
const types = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript',
  '.json': 'application/json',
  '.png': 'image/png',
  '.webmanifest': 'application/manifest+json',
  '.css': 'text/css',
  '.band': 'application/octet-stream',
};
createServer(async (req, res) => {
  const url = new URL(req.url, `http://localhost:${port}`),
    open = /^\/(icon\.png|manifest\.webmanifest)$/.test(url.pathname);
  const chunks = [];
  for await (const c of req) chunks.push(c);
  const reply = open
    ? undefined
    : await middleware(
        new Request(url, {
          method: req.method,
          headers: req.headers,
          body: ['GET', 'HEAD'].includes(req.method) ? undefined : Buffer.concat(chunks),
        }),
      );
  if (reply) {
    res.writeHead(reply.status, Object.fromEntries(reply.headers));
    return res.end(await reply.text());
  }
  const path = normalize(url.pathname === '/' ? '/index.html' : decodeURIComponent(url.pathname));
  const file = path.endsWith('.band')
    ? join(root, '../backing', basename(path)) // these two are in Blob, when live
    : path === '/songs/station.json'
      ? join(root, '../station.json')
      : join(root, path);
  try {
    const body = await readFile(file);
    res.writeHead(200, { 'content-type': types[extname(file)] ?? 'application/octet-stream' });
    res.end(body);
  } catch {
    res.writeHead(404);
    res.end('Not found');
  }
}).listen(port, '127.0.0.1', () => console.log(`http://localhost:${port}`));
