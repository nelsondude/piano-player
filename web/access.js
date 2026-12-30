// Who may enter: a person with a code of their own (people.mjs makes those). It leaves a cookie that names them, signed
// with SITE_PASSWORD. That was once a password for the whole family, and opens nothing now.
import { database } from './database.js';

const YEAR = 31536000,
  FRESH = 60000; // ms to go by the list of people before reading it again. Removing someone takes this long
const hex = bytes => [...new Uint8Array(bytes)].map(b => b.toString(16).padStart(2, '0')).join('');
const bytes = text => new TextEncoder().encode(text);

async function sign(text) {
  const key = await crypto.subtle.importKey(
    'raw',
    bytes(process.env.SITE_PASSWORD),
    { name: 'HMAC', hash: 'SHA-256' },
    false,
    ['sign'],
  );
  return hex(await crypto.subtle.sign('HMAC', key, bytes(text)));
}
// The middleware reads the song list with this, for the preview of a shared song. It opens nothing else.
export const catalogKey = () => sign('catalog');

// Codes are long and random, so a plain hash is enough. Capitals, spaces and dashes don't matter.
export const hashCode = async code =>
  hex(await crypto.subtle.digest('SHA-256', bytes(code.toUpperCase().replace(/[^A-Z0-9]/g, ''))));

let known = [],
  read = 0;
async function people(latest) {
  if (!process.env.TURSO_DATABASE_URL) return [];
  if (latest || Date.now() - read > FRESH) {
    known = (await database().execute('select id, name, code from people')).rows;
    read = Date.now();
  }
  return known;
}

// The value for the cookie, or nothing if it is nobody's code.
async function enter(given) {
  const code = await hashCode(given),
    person = (await people(true)).find(p => p.code === code);
  if (!person) return;
  const about = `${person.id}.${person.code}`;
  return `${about}.${await sign(about)}`;
}
const cookie = (request, value, age) =>
  `piano=${value}; Path=/; Max-Age=${age}; HttpOnly; SameSite=Lax${new URL(request.url).protocol === 'https:' ? '; Secure' : ''}`;
export async function signIn(request, given) {
  const value = await enter(given);
  return value && cookie(request, value, YEAR);
}
export const signOut = request => cookie(request, '', 0);

// Who is asking: a person ({ id, name }), or nobody we know (null).
export async function visitor(request) {
  const value = (request.headers.get('cookie') ?? '').match(/(?:^|;\s*)piano=([^;]*)/)?.[1];
  if (!value) return null;
  const [id, code, signature] = value.split('.');
  if (!signature || signature !== (await sign(`${id}.${code}`))) return null;
  try {
    const person = (await people()).find(p => p.id === id && p.code === code);
    return person ? { id, name: person.name } : null;
  } catch (error) {
    console.error(error); // the music doesn't need the database, so a signed cookie is enough while it is away
    return { id, name: '' };
  }
}
