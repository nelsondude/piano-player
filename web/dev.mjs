// Local preview that runs the real middleware:  SITE_PASSWORD=test node dev.mjs   (then "test" is your code)
// People and favorites are in a file of its own, never the real database. To add someone to it:
//   TURSO_DATABASE_URL=file:../.local/dev.db CODES=../.local/dev-people.txt node people.mjs add "Name"
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { basename, extname, join, normalize } from 'node:path';
import { createClient } from '@libsql/client';
import { hashCode } from './access.js';
import { SCHEMA, useDatabase } from './database.js';
import * as favorites from './api/favorites.js';
import middleware from './middleware.js';

const root = new URL('./public', import.meta.url).pathname,
  port = Number(process.env.PORT ?? 4173);
process.env.TURSO_DATABASE_URL =
  process.env.DEV_DATABASE ?? `file:${new URL('../.local/dev.db', import.meta.url).pathname}`;
// SITE_PASSWORD is also the code of someone called Dev here.
const dev = {
  sql: "insert into people values ('dev', 'Dev', ?) on conflict (id) do update set code = excluded.code",
  args: [await hashCode(process.env.SITE_PASSWORD)],
};
await useDatabase(createClient({ url: process.env.TURSO_DATABASE_URL })).batch([...SCHEMA, dev], 'write');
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
    open = /^\/(icon\.png|preview\.png|manifest\.webmanifest)$/.test(url.pathname);
  const chunks = [];
  for await (const c of req) chunks.push(c);
  const request = () =>
    new Request(url, {
      method: req.method,
      headers: req.headers,
      body: ['GET', 'HEAD'].includes(req.method) ? undefined : Buffer.concat(chunks),
    });
  let reply = open ? undefined : await middleware(request());
  if (!reply && url.pathname === '/api/favorites') reply = await favorites[req.method](request());
  if (reply) {
    res.writeHead(reply.status, Object.fromEntries(reply.headers));
    return res.end(await reply.text());
  }
  const path = normalize(url.pathname === '/' ? '/index.html' : decodeURIComponent(url.pathname));
  const file = path.endsWith('.band') ? join(root, '../backing', basename(path)) : join(root, path); // Blob, when live
  try {
    const body = await readFile(file);
    res.writeHead(200, { 'content-type': types[extname(file)] ?? 'application/octet-stream' });
    res.end(body);
  } catch {
    res.writeHead(404);
    res.end('Not found');
  }
}).listen(port, '127.0.0.1', () => console.log(`http://localhost:${port}`));
