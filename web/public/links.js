// Addresses. What is on screen is written after the #, so a view can be shared, reloaded and left with Back:
//   #genre:jazz?q=blue&mood=calm&sort=short
// It stays after the # because a link opened where music is playing then changes the view without reloading the page.
'use strict';
const plain = t => t.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();
const split = id => {
  const i = id.indexOf(':');
  return i < 0 ? [id, ''] : [id.slice(0, i), id.slice(i + 1)];
};
// Also escapes what apps leave out when they turn text into a link, such as a closing bracket.
const escaped = text =>
  encodeURIComponent(text)
    .replace(/[!'()*]/g, c => '%' + c.charCodeAt(0).toString(16).toUpperCase())
    .replace(/%3A/g, ':');
// The address of a view, or '' for home as it opens.
function linkTo({ id = '', words = '', mood = '', sort = '' }) {
  const more = new URLSearchParams(Object.entries({ q: words, mood, sort }).filter(([, value]) => value)).toString();
  return id || more ? '#' + escaped(id) + (more && '?' + more) : '';
}
function readLink(hash) {
  const text = hash.replace(/^#/, ''),
    i = text.indexOf('?'),
    more = new URLSearchParams(i < 0 ? '' : text.slice(i + 1));
  let id = i < 0 ? text : text.slice(0, i);
  try {
    id = decodeURIComponent(id);
  } catch {} // not one of ours, so nothing will be found under it
  return { id, words: more.get('q') ?? '', mood: more.get('mood') ?? '', sort: more.get('sort') ?? '' };
}
// The view a pasted link to this site leads to, or null for any other text. An iPhone opens links in Safari, never in
// the app on the Home Screen, so pasting one into the search is how it gets there.
function pasted(text) {
  const link = URL.parse?.(text.trim());
  if (link?.origin !== location.origin) return null;
  const song = link.pathname.match(/^\/song\/([\w-]+)$/);
  return song ? linkTo({ id: 'song:' + song[1] }) : link.hash;
}
// The id as the catalog spells it, also when a link differs in accents or capitals. Null if there is no such thing.
const alone = ['', 'artists', 'performers', 'all', 'loved', 'captured', 'backed', 'pasted', 'downloaded'];
// Several people are written with commas between them, and each has a view.
const each = names => (names ? names.split(', ') : []);
const tag = s => (s.backing ? (s.part ?? 'Backing') : ''); // what plays besides the piano, as a song's row shows it
const namesIn = {
  song: s => [s.id],
  artist: s => each(s.composer),
  performer: s => each(s.performer),
  list: s => Object.keys(s.lists ?? {}),
  genre: s => [s.genre],
  mood: s => [s.mood],
  with: s => [tag(s)].filter(Boolean),
};
function findId(id, songs) {
  if (alone.includes(id)) return id;
  const [kind, name] = split(id);
  if (!Object.hasOwn(namesIn, kind) || !name) return null;
  const names = [...new Set(songs.flatMap(namesIn[kind]))].filter(Boolean),
    found = names.includes(name) ? name : names.find(n => plain(n) === plain(name));
  return found === undefined ? null : `${kind}:${found}`;
}
