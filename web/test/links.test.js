// The addresses of views, there and back:  npm test
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import vm from 'node:vm';
import { test } from 'vite-plus/test';
import middleware from '../middleware.js';

const context = vm.createContext({ URLSearchParams });
vm.runInContext(
  (await readFile(new URL('../public/links.js', import.meta.url), 'utf8')) +
    ';globalThis.kit = { linkTo, readLink, findId };',
  context,
);
const { linkTo, readLink, findId } = context.kit;
const view = more => ({ id: '', words: '', mood: '', sort: '', ...more });

test('a view survives its address', () => {
  for (const place of [
    {},
    { words: 'clair de lune' },
    { id: 'artists', words: 'ó', sort: 'title' },
    { id: 'genre:film and tv', mood: 'calm', sort: 'short', words: '100% & more? #1 + a=b' },
    { id: 'artist:Ólafur Arnalds' },
    { id: 'artist:久石 譲' },
    { id: 'artist:Сергей Рахманинов', words: 'прелюдия' },
    { id: 'list:Why? (50% off): A & B #2 / C + D' },
  ]) {
    const link = linkTo(place);
    assert.match(link, /^(#[\w:%.?&=+~-]+)?$/, 'nothing that could cut a link short');
    assert.equal(new URL(link, 'https://site/').hash, link, 'the browser keeps it as it is');
    assert.deepEqual({ ...readLink(link) }, view(place));
  }
  assert.equal(linkTo({}), '');
  assert.equal(linkTo({ id: 'genre:jazz', mood: 'calm' }), '#genre:jazz?mood=calm');
});

test('links from before still open, and broken ones do no harm', () => {
  assert.equal(readLink('#genre%3Ajazz').id, 'genre:jazz');
  assert.equal(readLink('#artist%3AFr%C3%A9d%C3%A9ric%20Chopin').id, 'artist:Frédéric Chopin');
  assert.equal(readLink('#artist:50%').id, 'artist:50%');
  assert.deepEqual({ ...readLink('') }, view());
});

test('names are found as the catalog spells them', () => {
  const songs = [
    {
      id: 'chopin-waltz',
      composer: 'Frédéric Chopin',
      genre: 'classical',
      mood: 'calm',
      lists: { 'Study Music 100': 1 },
    },
    { id: 'summer', composer: '久石 譲', genre: 'film and tv', mood: 'lively' },
  ];
  const all = {
    'artist:Frédéric Chopin': 'artist:Frédéric Chopin',
    ['artist:Frédéric Chopin'.normalize('NFD')]: 'artist:Frédéric Chopin',
    'artist:frederic chopin': 'artist:Frédéric Chopin',
    'artist:久石 譲': 'artist:久石 譲',
    'list:Study Music 100': 'list:Study Music 100',
    'song:summer': 'song:summer',
    loved: 'loved',
    '': '',
    'song:gone': null,
    'list:toString': null,
    'artist:': null,
    constructor: null,
    'constructor:a': null,
    song: null,
  };
  for (const [id, found] of Object.entries(all)) assert.equal(findId(id, songs), found, id);
});

test('the password page passes the link on', async () => {
  process.env.SITE_PASSWORD = 'test';
  const ask = async body =>
    middleware(new Request('https://site/login', { method: 'POST', body: new URLSearchParams({ password: body }) }));
  const wrong = await ask('nope');
  assert.equal(wrong.status, 401);
  assert.match(await wrong.text(), /action = '\/login' \+ location\.hash/);
  // A redirect without a # of its own keeps the one it was asked with.
  assert.equal((await ask('test')).headers.get('location'), '/');
});
