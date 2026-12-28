// Sends the pieces by Aria from the private Blob store. vercel.json maps /songs/station.json here.
import { get } from '@vercel/blob';
import { allowed, token } from '../password.js';

export async function GET(request) {
  const password = process.env.SITE_PASSWORD; // checked here as well as in middleware.js, next to the file itself
  if (!password || !allowed(request, await token(password))) return new Response('Password needed.', { status: 401 });
  const file = await get('station.json', { access: 'private', token: process.env.BLOB_READ_WRITE_TOKEN }).catch(
    () => null,
  );
  // An empty station is still an answer: sw.js saves the site only when every file arrives.
  return new Response(file?.statusCode === 200 ? file.stream : '[]', {
    headers: {
      'content-type': 'application/json',
      'x-content-type-options': 'nosniff',
      'cache-control': 'private, no-cache',
    },
  });
}
