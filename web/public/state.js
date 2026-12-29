// What everything else shares: settings, the catalog, and the collections songs are grouped into.
'use strict';
const $ = id => document.getElementById(id),
  audio = $('audio'),
  { stateAt } = PianoSignal,
  LEAD = 1.3; // seconds of idle signal before a song, for the piano to lock on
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
let waiting = []; // songs the listener queued, in order. They sit right after the current one in `queue`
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
  shift = saved('shift', 0), // ms the speakers are held back, to match the piano
  hear = saved('band', true) ? 'both' : 'piano', // or 'backing'. Of a song that has one. A solo backing is not saved
  parts = saved('parts', 'all'), // of a backing with both: 'all', 'voice' or 'band'
  speed = 1; // 1 as played. Not saved, so a reload is back to normal
let output = saved('output', 'disc'), // 'disc' sends the PianoDisc signal, 'virtual' plays the virtual piano
  instrument = saved('instrument', 'piano'), // or 'rhodes', an electric piano
  sway = saved('sway', 0.4), // the electric piano's tremolo, from side to side
  timbre = saved('timbre', 0), // its tone: -1 felt, 0 as recorded, 1 bright
  wet = saved('wet', 0.25), // how much reverb the virtual piano has
  decay = saved('decay', 2), // and how long it lasts, in seconds
  air = saved('air', 0.05); // how much of it the backing gets, which has the room it was recorded in already
const virtual = () => output === 'virtual',
  electric = () => instrument === 'rhodes',
  levelKey = () => (virtual() ? 'mix' : 'level'); // the backing's volume is set apart for each
let level = saved(levelKey(), 1); // how loud the backing is
const loved = new Set(saved('loved', []));
let people = saved('people', false); // leave out the songs Piano Player wrote itself

// ---- collections
const inSeason = new Date().getMonth() === 11;
const by = new Intl.Collator('en', { sensitivity: 'base', numeric: true }).compare;
// A collection is 'all', 'loved', 'captured' (keys and pedal recorded as played),
// 'backed' (other instruments on a backing track), or one of these kinds and a name, such as 'genre:jazz'.
const kinds = {
  all: () => true,
  loved: s => loved.has(s.id),
  captured: s => !!s.captured,
  backed: s => !!s.backing,
  pasted: s => !!s.pasted, // came through "Add songs from YouTube"
  downloaded: s => wanted.has(s.id),
  mood: (s, name) => s.mood === name,
  with: (s, name) => tag(s) === name, // 'Voice', 'Bass', 'Drums', 'Guitar', or 'Backing' for several instruments
  genre: (s, name) => s.genre === name,
  list: (s, name) => name in (s.lists ?? {}),
  artist: (s, name) => each(s.composer).includes(name), // who a song is known by, or who wrote it
  performer: (s, name) => each(s.performer).includes(name), // who plays or sings on this recording
  song: (s, name) => s.id === name,
};
// No YouTube link is not a sign of a generated song: the Disklavier recordings have none either.
const generated = s => /(^|\/ )Piano Player$/.test(s.composer),
  offered = () => (people ? songs.filter(s => !generated(s)) : songs);
const orders = {
  title: () => 0,
  artist: (a, b) => by(a.composer, b.composer),
  short: (a, b) => a.seconds - b.seconds,
  long: (a, b) => b.seconds - a.seconds,
  new: (a, b) => b.added - a.added,
  old: (a, b) => a.added - b.added,
}; // the catalog is in title order
// The performer, where that is not the artist.
const guest = s => (s.performer !== s.composer && s.performer) || '',
  credit = s => [s.composer, guest(s)].filter(Boolean).join(' · ');
function songsIn({ id, mood, sort }) {
  const [kind, name] = split(id),
    found = offered().filter(s => kinds[kind]?.(s, name) && (!mood || s.mood === mood));
  const usual = kind === 'pasted' ? orders.new : orders.title;
  return found.sort(orders[sort] ?? (kind === 'list' ? (a, b) => a.lists[name] - b.lists[name] : usual));
}
function nameOf(id) {
  const [kind, name] = split(id);
  const fixed = {
    all: 'All songs',
    loved: 'Favorites',
    captured: 'Recorded on a real piano',
    backed: 'With a backing track',
    pasted: 'Added from YouTube',
    downloaded: 'Downloaded',
  };
  if (kind in fixed) return fixed[kind];
  if (kind === 'song') return songs.find(s => s.id === name)?.title ?? '';
  if (['artist', 'performer', 'with'].includes(kind)) return name;
  if (kind === 'list') return name.replace(/^Study Music 100$/, 'Study Music').split(' - ')[0];
  return name === 'film and tv' ? 'Film and TV' : name[0].toUpperCase() + name.slice(1);
}
