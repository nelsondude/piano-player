// Sends a song's backing track from the private Blob store. vercel.json maps /songs/<id>.band here.
import { get } from '@vercel/blob';
import { allowed, token } from '../password.js';

export async function GET(request) {
  const password = process.env.SITE_PASSWORD; // checked here as well as in middleware.js, next to the file itself
  if (!password || !allowed(request, await token(password))) return new Response('Password needed.', { status: 401 });
  const id = new URL(request.url).searchParams.get('id') ?? '';
  if (!/^[\w.-]+$/.test(id)) return new Response('Not found', { status: 404 });
  const file = await get(`${id}.band`, { access: 'private', token: process.env.BLOB_READ_WRITE_TOKEN });
  if (file?.statusCode !== 200) return new Response('Not found', { status: 404 });
  return new Response(file.stream, {
    headers: {
      'content-type': 'application/octet-stream',
      'x-content-type-options': 'nosniff',
      'cache-control': 'private, max-age=2592000', // the address changes with the track (?v=)
    },
  });
}
