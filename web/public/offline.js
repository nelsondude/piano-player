// Keeping songs and the virtual piano on this phone, for playing without internet. sw.js keeps the site itself.
'use strict';
const SHELF = 'downloads',
  shelf = () => globalThis.caches?.open(SHELF);
const notesOf = song => `/songs/${encodeURIComponent(song.id)}.notes?v=${song.notes ?? 1}`,
  bandOf = song => `/songs/${encodeURIComponent(song.id)}.band?v=${song.backing}`,
  // Pieces by Aria carry their notes, and the site's own copy of the station keeps them.
  filesOf = song => (song.aria ? [] : song.backing ? [notesOf(song), bandOf(song)] : [notesOf(song)]);
const pathOf = url => new URL(url, location).pathname,
  addressOf = url => pathOf(url) + new URL(url, location).search;
const wanted = new Set(saved('wanted', [])); // ids of the songs the listener asked to keep
let stored = new Map(), // path to the address, with its version, of every file kept here
  fetching = null, // the download in progress: { done, of }
  trouble = '';
// A phone can say it is online while nothing gets through, so what the last request found counts too.
let reached = true;
const online = () => navigator.onLine && reached;
async function ask(url, options) {
  let got = false;
  try {
    const reply = await fetch(url, options);
    got = true;
    return reply;
  } finally {
    if (got !== reached) {
      reached = got;
      setTimeout(connection);
    }
  }
}
const check = () => ask('/icon.png', { method: 'HEAD', cache: 'no-store' }).catch(() => {});
setInterval(() => reached || document.hidden || check(), 20000);
// The connection came or went.
function connection() {
  if (!songs.length) return;
  showDownloads();
  if (online()) fetchWanted();
  prepare();
}
// An older version will do for playing; the next visit with internet replaces it.
const kept = song => filesOf(song).every(url => stored.has(pathOf(url))),
  upToDate = song => filesOf(song).every(url => stored.get(pathOf(url)) === url);
const reachable = song => online() || kept(song) || (cache.has(song.id) && (!song.backing || bytes.has(song.id)));

// A file from this phone, or else from the internet.
async function load(url) {
  const path = pathOf(url),
    here = stored.get(path),
    get = async address => (await shelf())?.match(address);
  let reply = here && (here === url || !online()) ? await get(here) : null;
  if (reply) return reply;
  try {
    reply = await ask(url);
    if (reply.ok || !here) return reply;
  } catch (error) {
    if (!here) throw error;
  }
  return (await get(here)) ?? reply;
}
async function keep(url) {
  const reply = await ask(url);
  if (!reply.ok) throw Error('This could not be downloaded.');
  const data = await reply.blob(), // whole before it is stored
    path = pathOf(url),
    before = stored.get(path),
    store = await shelf();
  await store.put(url, new Response(data, { headers: { 'content-type': 'application/octet-stream' } }));
  stored.set(path, url);
  if (before && before !== url) await store.delete(before);
}
async function drop(url) {
  const here = stored.get(pathOf(url));
  if (!here) return;
  stored.delete(pathOf(url));
  await (await shelf()).delete(here);
}
const saveWanted = () => save('wanted', [...wanted]);
const explain = error =>
  error?.name === 'QuotaExceededError'
    ? 'This phone is out of space. Remove some downloads and try again.'
    : online()
      ? 'Some downloads didn’t finish. They carry on the next time you open this.'
      : 'Downloads carry on when you’re back on the internet.';

// ---- songs
// About how much a song takes: its notes, and 6 KB for every second of backing track.
const sizeOf = list => list.reduce((sum, s) => sum + 9000 + (s.backing ? s.seconds * 6300 : 0), 0);
const megabytes = n => `${Math.max(1, Math.round(n / 1e6)).toLocaleString('en')} MB`;
function download(list) {
  const need = list.filter(s => !kept(s));
  if (
    sizeOf(need) > 60e6 &&
    !confirm(`Download ${songCount(need.length)}? That takes about ${megabytes(sizeOf(need))}.`)
  )
    return;
  for (const song of list) wanted.add(song.id);
  saveWanted();
  navigator.storage?.persist?.().catch(() => {}); // asks the browser not to clear them by itself
  fetchWanted();
}
async function remove(list) {
  for (const song of list) wanted.delete(song.id);
  saveWanted();
  for (const song of list)
    for (const url of [notesOf(song), `/songs/${encodeURIComponent(song.id)}.band`]) await drop(url);
  showDownloads();
}
// Works through everything wanted that isn't here yet, and picks up songs added meanwhile.
async function fetchWanted() {
  if (fetching || !globalThis.caches) return showDownloads();
  const missing = () => songs.filter(s => wanted.has(s.id) && !upToDate(s) && !failed.has(s.id)),
    failed = new Set(),
    busy = new Set();
  if (!missing().length) return showDownloads();
  fetching = { done: 0, of: 0 };
  trouble = '';
  const helper = async () => {
    for (let song; (song = missing().find(s => !busy.has(s.id)));) {
      busy.add(song.id);
      try {
        for (const url of filesOf(song)) if (stored.get(pathOf(url)) !== url) await keep(url);
        if (!wanted.has(song.id)) await remove([song]); // changed their mind meanwhile
      } catch (error) {
        failed.add(song.id);
        trouble = explain(error);
        if (error?.name === 'QuotaExceededError' || !online()) for (const s of missing()) failed.add(s.id);
      }
      busy.delete(song.id);
      fetching.done++;
      showDownloads();
    }
  };
  Object.defineProperty(fetching, 'of', { get: () => fetching.done + missing().length });
  showDownloads();
  await Promise.all([helper(), helper(), helper(), helper()]);
  fetching = null;
  showDownloads();
}

// ---- the virtual piano's samples, a pack for each instrument
const packs = {
  piano: { name: 'grand piano', files: null, share: null }, // files: what the samples are, once known
  rhodes: { name: 'electric piano', files: null, share: null }, // share: how much has arrived, while it is downloading
};
const listOf = kind => `/${kind}/index.json`,
  packPath = (kind, name) => `/${kind}/${name}.bin`,
  packUrl = (kind, name, file) => `${packPath(kind, name)}?v=${file.v}`;
async function packIndex(kind) {
  const pack = packs[kind];
  if (pack.files) return pack.files;
  const here = await (await shelf())?.match(listOf(kind)); // only there with every sample, so they always belong together
  const reply = here ?? (await ask(listOf(kind)));
  if (!reply.ok) throw Error(`The ${pack.name} could not be loaded.`);
  return (pack.files = await reply.json());
}
const complete = kind =>
  !!packs[kind].files && Object.keys(packs[kind].files.files).every(name => stored.has(packPath(kind, name)));
const packKept = kind => stored.has(listOf(kind)) && complete(kind);
async function loadPack(kind, name, file) {
  const url = packUrl(kind, name, file);
  if (globalThis.caches && stored.get(pathOf(url)) !== url)
    try {
      await keep(url); // so no sample is ever fetched twice
    } catch (error) {
      if (!online()) throw Error(`Download the ${packs[kind].name} first, to play it without internet.`);
    }
  const reply = await load(url);
  if (!reply.ok) throw Error(`The ${packs[kind].name} could not be loaded.`);
  finishPack(kind);
  return reply.arrayBuffer();
}
// Once every sample is here, the list of them goes too, and the instrument is complete.
async function finishPack(kind) {
  if (!globalThis.caches || stored.has(listOf(kind)) || !complete(kind)) return;
  await (await shelf()).put(listOf(kind), Response.json(packs[kind].files));
  stored.set(listOf(kind), listOf(kind));
  showDownloads();
}
async function downloadPack(kind) {
  const pack = packs[kind];
  if (pack.share !== null) return;
  pack.share = 0;
  trouble = '';
  showDownloads();
  navigator.storage?.persist?.().catch(() => {});
  try {
    const { files, bytes } = await packIndex(kind),
      todo = Object.entries(files).filter(
        ([name, file]) => stored.get(packPath(kind, name)) !== packUrl(kind, name, file),
      );
    let left = todo.reduce((sum, [, file]) => sum + file.bytes, 0);
    pack.share = 1 - left / bytes;
    const helper = async () => {
      for (let next; (next = todo.shift());) {
        await keep(packUrl(kind, ...next));
        left -= next[1].bytes;
        pack.share = 1 - left / bytes;
        showDownloads();
      }
    };
    await Promise.all([helper(), helper(), helper()]);
    await finishPack(kind);
  } catch (error) {
    trouble = explain(error);
  }
  pack.share = null;
  showDownloads();
}
async function removePack(kind) {
  for (const path of [...stored.keys()].filter(p => p.startsWith(`/${kind}/`))) await drop(path);
  packs[kind].files = null;
  VirtualPiano.forget();
  showDownloads();
}

// ---- starting up
const shelfReady = (async () => {
  try {
    const store = await shelf();
    for (const { url } of (await store?.keys()) ?? []) stored.set(pathOf(url), addressOf(url));
    for (const kind of Object.keys(packs)) if (stored.has(listOf(kind))) await packIndex(kind);
  } catch {} // private browsing: nothing is kept, and everything still plays with internet
})();
// Once the catalog is here: finish what was asked for, and let go of songs that left the library.
async function tidyDownloads() {
  const known = new Set(songs.flatMap(s => (wanted.has(s.id) ? filesOf(s).map(pathOf) : [])));
  for (const path of [...stored.keys()]) if (path.startsWith('/songs/') && !known.has(path)) await drop(path);
  if (online()) fetchWanted();
}
navigator.serviceWorker?.register('/sw.js').catch(() => {});
