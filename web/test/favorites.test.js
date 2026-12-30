// Codes, and the favorites kept for whoever has one:  npm test
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { createClient } from '@libsql/client';
import { beforeAll, test } from 'vite-plus/test';
import { catalogKey, hashCode } from '../access.js';
import { GET, POST } from '../api/favorites.js';
import { SCHEMA, useDatabase } from '../database.js';
import middleware from '../middleware.js';

const db = createClient({ url: ':memory:' });
const addPerson = async (id, code) =>
  db.execute({ sql: 'insert into people values (?, ?, ?)', args: [id, id, await hashCode(code)] });
beforeAll(async () => {
  process.env.SITE_PASSWORD = 'test';
  process.env.TURSO_DATABASE_URL = ':memory:';
  useDatabase(db);
  await db.batch(SCHEMA, 'write');
  await addPerson('ann', 'AAAA-BBBB-CCCC');
  await addPerson('bob', 'DDDD-EEEE-FFFF');
});
const signIn = async password => {
  const reply = await middleware(
    new Request('https://site/login', { method: 'POST', body: new URLSearchParams({ password }) }),
  );
  // A redirect without a # of its own keeps the one it was asked with.
  if (reply.status === 303) assert.equal(reply.headers.get('location'), '/');
  return { status: reply.status, cookie: reply.headers.get('set-cookie')?.split(';')[0] };
};
const enter = cookie => middleware(new Request('https://site/', { headers: { cookie } }));
const read = async cookie => (await GET(new Request('https://site/api/favorites', { headers: { cookie } }))).json();
const change = (cookie, body) =>
  POST(new Request('https://site/api/favorites', { method: 'POST', headers: { cookie }, body: JSON.stringify(body) }));

test('each person has their own favorites', async () => {
  const ann = (await signIn('aaaa bbbbcccc')).cookie, // as someone would type it on a phone
    bob = (await signIn('DDDD-EEEE-FFFF')).cookie;
  assert.equal(await enter(ann), undefined);
  assert.deepEqual((await (await change(ann, { add: ['one', 'two'] })).json()).songs, ['one', 'two']);
  await change(ann, { add: ['two', 'three'], remove: ['one'] });
  assert.deepEqual(new Set((await read(ann)).songs), new Set(['two', 'three']));
  assert.deepEqual(await read(bob), { id: 'bob', name: 'bob', songs: [] });
});

test('the old family password opens nothing, on a new device or one that used it', async () => {
  assert.equal((await signIn('test')).status, 401);
  const key = await crypto.subtle.importKey('raw', Buffer.from('test'), { name: 'HMAC', hash: 'SHA-256' }, false, [
    'sign',
  ]);
  const old = Buffer.from(await crypto.subtle.sign('HMAC', key, Buffer.from('piano-radio-v1'))).toString('hex');
  assert.equal((await enter(`piano=${old}`)).status, 401);
});

test('the key to the song list opens only that', async () => {
  const ask = async (path, key) =>
    middleware(new Request('https://site' + path, { headers: { 'x-catalog': key ?? (await catalogKey()) } }));
  assert.equal(await ask('/songs/catalog.json'), undefined);
  assert.equal((await ask('/songs/catalog.json', 'wrong')).status, 401);
  assert.equal((await ask('/')).status, 401);
});

test('nothing opens for a wrong code, or a cookie someone changed', async () => {
  for (const wrong of ['', '-', 'AAAA-BBBB-CCCD']) assert.equal((await signIn(wrong)).status, 401);
  const { cookie } = await signIn('AAAA-BBBB-CCCC');
  for (const bad of ['', 'piano=', 'piano=bob', cookie.replace('ann', 'bob'), cookie.slice(0, -1)]) {
    assert.equal((await enter(bad)).status, 401, bad);
    assert.equal((await GET(new Request('https://site/', { headers: { cookie: bad } }))).status, 401);
  }
});

test('only song ids are kept', async () => {
  const { cookie } = await signIn('AAAA-BBBB-CCCC');
  for (const body of [{ add: 'one' }, { add: [1.5, {}] }, { add: ["'; drop"] }, { add: Array(5001).fill('a') }])
    assert.equal((await change(cookie, body)).status, 400);
});

test('the music plays on while the database is away, and a removed person is out', async () => {
  const { cookie } = await signIn('DDDD-EEEE-FFFF');
  const later = Date.now() + 120000,
    now = Date.now;
  Date.now = () => later;
  const error = console.error;
  console.error = () => {};
  try {
    useDatabase({ execute: () => Promise.reject(Error('away')) });
    assert.equal(await enter(cookie), undefined);
    assert.equal((await signIn('AAAA-BBBB-CCCC')).status, 503);
    useDatabase(db);
    await db.execute("delete from people where id = 'bob'");
    assert.equal((await enter(cookie)).status, 401);
  } finally {
    Date.now = now;
    console.error = error;
  }
});

test('no two scripts of the page define the same name', async () => {
  const page = await readFile(new URL('../public/index.html', import.meta.url), 'utf8'),
    owner = {};
  for (const [, file] of page.matchAll(/<script src="\/([\w.]+)"/g)) {
    const code = await readFile(new URL('../public/' + file, import.meta.url), 'utf8');
    for (const [, name] of code.matchAll(/^(?:async )?(?:function\*?|const|let|class) (\w+)/gm)) {
      assert.ok(!Object.hasOwn(owner, name), `${name} is in ${owner[name]} and ${file}`);
      owner[name] = file;
    }
  }
  assert.ok(owner.love === 'favorites.js' && owner.play === 'player.js');
});
