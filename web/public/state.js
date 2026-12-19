// What everything else shares: settings, the catalog, and the collections songs are grouped into.
'use strict';
const $ = id => document.getElementById(id),
  audio = $('audio'),
  { stateAt } = PianoSignal,
  LEAD = 1.3;
const saved = (key, fallback) => {
  try {
    return JSON.parse(localStorage.getItem(key)) ?? fallback;
  } catch {
    return fallback;
  }
};
const save = (key, value) => {
  try {
    localStorage.setItem(key, JSON.stringify(value));
  } catch {}
};
const clock = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;

let songs = [],
  queue = [],
  at = -1; // play order, and where we are in it
let current = null; // { song, events, from } for the signal in the audio element
let paused = 0,
  playing = false,
  turn = 0; // paused: ms to resume from. turn: cancels stale requests
let want = false; // what the listener last asked for. Buttons follow this, not the audio
let pending = null; // { song, from } being prepared
let interrupted = false; // paused by a call or similar, so the phone may resume it
let stopAt = null; // sleep timer: stop at the end of the song playing at this time
let live = ''; // address of the song signal, as opposed to idle or key-release signals
let ready = null; // the next song, encoded ahead so it can start with the screen locked
let shuffle = saved('shuffle', true),
  source = saved('source', { id: 'all' }),
  loud = saved('loud', 1),
  shift = saved('shift', 0),
  band = saved('band', true);
const loved = new Set(saved('loved', []));

// ---- collections
const inSeason = new Date().getMonth() === 11;
const plain = t => t.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase(),
  by = new Intl.Collator('en', { sensitivity: 'base', numeric: true }).compare;
// A collection is 'all', 'loved', 'captured' (keys and pedal recorded as played), or one of these kinds and a name, such as 'genre:jazz'.
const kinds = {
  all: () => true,
  loved: s => loved.has(s.id),
  captured: s => !!s.captured,
  mood: (s, name) => s.mood === name,
  genre: (s, name) => s.genre === name,
  list: (s, name) => name in (s.lists ?? {}),
  artist: (s, name) => s.composer === name,
};
const split = id => {
  const i = id.indexOf(':');
  return i < 0 ? [id, ''] : [id.slice(0, i), id.slice(i + 1)];
};
const orders = {
  title: () => 0,
  artist: (a, b) => by(a.composer, b.composer),
  short: (a, b) => a.seconds - b.seconds,
  long: (a, b) => b.seconds - a.seconds,
}; // the catalog is in title order
function songsIn({ id, mood, sort }) {
  const [kind, name] = split(id),
    found = songs.filter(s => kinds[kind]?.(s, name) && (!mood || s.mood === mood));
  return found.sort(orders[sort] ?? (kind === 'list' ? (a, b) => a.lists[name] - b.lists[name] : orders.title));
}
function nameOf(id) {
  const [kind, name] = split(id);
  const fixed = { all: 'All songs', loved: 'Favorites', captured: 'Recorded on a real piano' };
  if (kind in fixed) return fixed[kind];
  if (kind === 'artist') return name;
  if (kind === 'list') return name.replace(/^Study Music 100$/, 'Study Music').split(' - ')[0];
  return name === 'film and tv' ? 'Film and TV' : name[0].toUpperCase() + name.slice(1);
}
