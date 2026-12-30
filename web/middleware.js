// Every file needs a person's code. Set SITE_PASSWORD, which signs the cookies, in the Vercel project.
import { catalogKey, signIn, signOut, visitor } from './access.js';

export const config = { matcher: '/((?!icon\\.png|preview\\.png|manifest\\.webmanifest).*)' };

const escape = text => text.replace(/[&<>"]/g, c => `&#${c.charCodeAt(0)};`);
// A shared link is /song/<id>, because Messages can't see what is after a #. Without a code it still tells the
// song's name and picture, for the preview, and nothing else of the site.
let catalog;
async function songAt(url) {
  const id = url.pathname.match(/^\/song\/([\w-]+)$/)?.[1];
  if (!id) return;
  catalog ??= fetch(new URL('/songs/catalog.json', url), { headers: { 'x-catalog': await catalogKey() } }).then(
    async r => {
      if (!r.ok) throw Error(`The catalog answered ${r.status}`);
      return new Map((await r.json()).map(song => [song.id, song]));
    },
  );
  try {
    return (await catalog).get(id);
  } catch (error) {
    catalog = undefined; // ask again next time
    console.error(error);
  }
}
async function preview(song, url) {
  const performer = song.performer === song.composer ? '' : song.performer,
    title = [song.title, song.composer, performer].filter(Boolean).join(' · ');
  let image = new URL('/preview.png', url).href;
  for (const size of song.youtube ? ['maxresdefault', 'hqdefault'] : []) {
    const picture = `https://i.ytimg.com/vi/${song.youtube.split('&')[0]}/${size}.jpg`; // the large one is not there for every video
    const there = await fetch(picture, { method: 'HEAD', signal: AbortSignal.timeout(2000) }).catch(() => null);
    if (!there?.ok) continue;
    image = picture;
    break;
  }
  const tags = { title, image, url: url.origin + url.pathname, type: 'music.song', site_name: 'Piano radio' };
  return Object.entries(tags)
    .map(([name, value]) => `<meta property="og:${name}" content="${escape(value)}">`)
    .join('');
}

// The browser keeps what is after the # to itself, so the form carries it to the page that opens.
const page = (message, status, about = '', to = '') =>
  new Response(
    `<!DOCTYPE html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>Piano radio</title>${about}<link rel="apple-touch-icon" href="/icon.png"><link rel="manifest" href="/manifest.webmanifest">
<style>body{margin:0;min-height:100svh;display:grid;place-items:center;background:#141213;color:#f6f0e4;font:17px/1.5 system-ui,sans-serif}
form{width:min(320px,calc(100vw - 40px));display:grid;gap:14px}h1{font:500 34px/1.1 Georgia,serif;margin:0}p{margin:0;color:#ff9c9c}
input,button{font:inherit;padding:13px 14px;border-radius:10px;border:1px solid #57504f;background:#1f1c1d;color:inherit}
button{background:#b3202f;border:0;color:#fff;font-weight:600;cursor:pointer}:focus-visible{outline:3px solid #f6f0e4;outline-offset:2px}</style>
<form method="post" action="/login${to}"><h1>Piano radio</h1><label for="p">Your code</label>
<input id="p" name="password" type="password" autocomplete="current-password" required autofocus>${message ? `<p role="alert">${message}</p>` : ''}<button>Open</button></form>
<script>if (location.hash) document.forms[0].action = '/login' + location.hash</script></html>`,
    { status, headers: { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-store' } },
  );

const leave = (to, setCookie) =>
  new Response(null, { status: 303, headers: { location: to, 'cache-control': 'no-store', 'set-cookie': setCookie } });

export default async function middleware(request) {
  if (!process.env.SITE_PASSWORD) return new Response('SITE_PASSWORD is not set.', { status: 503 });
  const url = new URL(request.url);
  if (url.pathname === '/login') {
    if (request.method !== 'POST') return page('', 200);
    const given = String((await request.formData()).get('password') ?? '').trim();
    try {
      const cookie = await signIn(request, given);
      return cookie
        ? leave('/', cookie)
        : page('That code didn’t work. The old family password doesn’t open the site any more.', 401);
    } catch (error) {
      console.error(error);
      return page('Codes can’t be checked right now. Try again in a minute.', 503);
    }
  }
  if (url.pathname === '/logout' && request.method === 'POST')
    return new Response(null, { status: 204, headers: { 'set-cookie': signOut(request) } });
  const key = request.headers.get('x-catalog');
  if (key && url.pathname === '/songs/catalog.json' && key === (await catalogKey())) return;
  const entered = await visitor(request);
  if (url.pathname.startsWith('/song/')) {
    const song = await songAt(url),
      to = song ? `#song:${song.id}` : '';
    if (entered)
      return new Response(null, { status: 302, headers: { location: '/' + to, 'cache-control': 'no-store' } });
    if (song) return page('', 200, await preview(song, url), to); // not 401, which would have no preview
  }
  if (entered) return; // continue to the file
  return page('', 401);
}
