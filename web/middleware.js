// One shared family password guards every file. Set SITE_PASSWORD in the Vercel project.
import { allowed, token } from './password.js';

export const config = { matcher: '/((?!icon\\.png|manifest\\.webmanifest).*)' };

const YEAR = 31536000;

// The browser keeps what is after the # to itself, so the form carries it to the page that opens.
const page = (message, status) =>
  new Response(
    `<!DOCTYPE html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>Piano radio</title><link rel="apple-touch-icon" href="/icon.png"><link rel="manifest" href="/manifest.webmanifest">
<style>body{margin:0;min-height:100svh;display:grid;place-items:center;background:#141213;color:#f6f0e4;font:17px/1.5 system-ui,sans-serif}
form{width:min(320px,calc(100vw - 40px));display:grid;gap:14px}h1{font:500 34px/1.1 Georgia,serif;margin:0}p{margin:0;color:#ff9c9c}
input,button{font:inherit;padding:13px 14px;border-radius:10px;border:1px solid #57504f;background:#1f1c1d;color:inherit}
button{background:#b3202f;border:0;color:#fff;font-weight:600;cursor:pointer}:focus-visible{outline:3px solid #f6f0e4;outline-offset:2px}</style>
<form method="post" action="/login"><h1>Piano radio</h1><label for="p">Family password</label>
<input id="p" name="password" type="password" autocomplete="current-password" required autofocus>${message ? `<p role="alert">${message}</p>` : ''}<button>Open</button></form>
<script>document.forms[0].action = '/login' + location.hash</script></html>`,
    { status, headers: { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-store' } },
  );

export default async function middleware(request) {
  const password = process.env.SITE_PASSWORD;
  if (!password) return new Response('SITE_PASSWORD is not set.', { status: 503 });
  const expected = await token(password);
  const url = new URL(request.url);
  if (url.pathname === '/login' && request.method === 'POST') {
    const given = String((await request.formData()).get('password') ?? '').trim();
    if ((await token(given || ' ')) !== expected) return page('That password didn’t work.', 401);
    return new Response(null, {
      status: 303,
      headers: {
        location: '/',
        'cache-control': 'no-store',
        'set-cookie': `piano=${expected}; Path=/; Max-Age=${YEAR}; HttpOnly; SameSite=Lax${url.protocol === 'https:' ? '; Secure' : ''}`,
      },
    });
  }
  if (allowed(request, expected)) return; // continue to the file
  return page('', 401);
}
