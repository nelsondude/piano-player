// Opens the site without internet. It keeps the pages, code and catalog; offline.js keeps the music.
'use strict';
const CACHE = 'shell',
  FONTS = /^https:\/\/fonts\.(googleapis|gstatic)\.com\//;
const SHELL = [
  '/',
  '/style.css',
  '/encoder.js',
  '/links.js',
  '/state.js',
  '/offline.js',
  '/player.js',
  '/virtual.js',
  '/screen.js',
  '/browse.js',
  '/about.js',
  '/align.js',
  '/add.js',
  '/favorites.js',
  '/app.js',
  '/mixer.js',
  '/icon.png',
  '/manifest.webmanifest',
  '/songs/catalog.json',
  '/songs/about.json',
  '/songs/playlists.json',
  '/songs/curated.json',
];
// All or nothing, so the copy never mixes two versions of the site, and never holds the password page.
async function refresh() {
  const replies = await Promise.all(SHELL.map(path => fetch(path, { cache: 'no-cache' })));
  if (!replies.every(reply => reply.ok)) throw Error('The site could not be saved.');
  const cache = await caches.open(CACHE);
  await Promise.all(replies.map((reply, i) => cache.put(SHELL[i], reply)));
}
const kept = async path => (await caches.open(CACHE)).match(path);
const away = new Set(); // pages opened from the copy, which get the rest from it too

addEventListener('install', event => event.waitUntil(refresh().then(() => skipWaiting())));
addEventListener('activate', event => event.waitUntil(clients.claim()));

async function open(event) {
  const copy = await kept('/');
  try {
    const signal = copy && AbortSignal.timeout(4000); // with a copy at hand, don't wait on a bad connection
    const reply = await fetch(event.request, { signal });
    if (reply.status < 500 || !copy) {
      if (reply.ok) event.waitUntil(refresh().catch(() => {}));
      return reply;
    }
  } catch (error) {
    if (!copy) throw error;
  }
  away.add(event.resultingClientId);
  return copy;
}
async function part(event, path) {
  if (away.has(event.clientId)) return (await kept(path)) ?? fetch(event.request);
  try {
    return await fetch(event.request);
  } catch (error) {
    const copy = await kept(path);
    if (copy) return copy;
    throw error;
  }
}
async function font(request) {
  const copy = await kept(request.url);
  if (copy) return copy;
  const reply = await fetch(request.url, { mode: 'cors', credentials: 'omit' });
  if (reply.ok) await (await caches.open(CACHE)).put(request.url, reply.clone());
  return reply;
}
addEventListener('fetch', event => {
  const { request } = event,
    url = new URL(request.url);
  if (request.method !== 'GET') return;
  if (FONTS.test(request.url)) return event.respondWith(font(request));
  if (url.origin !== location.origin) return;
  if (request.mode === 'navigate') {
    if (url.pathname === '/') event.respondWith(open(event));
  } else if (SHELL.includes(url.pathname)) event.respondWith(part(event, url.pathname));
});
