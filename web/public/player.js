// Getting songs ready, playing them, and the queue.
'use strict';
// --- signal ---
const jobs = new Map(),
  cache = new Map();
let serial = 0;
// Two workers, so a song someone is waiting for never queues behind the one prepared in advance.
const [urgent, ahead] = [0, 1].map(() => {
  const worker = new Worker('/encoder.js');
  worker.onmessage = ({ data }) => {
    const j = jobs.get(data.id);
    jobs.delete(data.id);
    data.error ? j.no(Error(data.error)) : j.ok(data.wav);
  };
  return job =>
    new Promise((ok, no) => {
      jobs.set(++serial, { ok, no });
      worker.postMessage({ id: serial, job });
    }).then(address);
});
const address = wav => URL.createObjectURL(new Blob([wav], { type: 'audio/wav' }));
async function eventsFor(song) {
  if (song === current?.song) return current.events;
  if (!cache.has(song.id)) {
    const reply = await fetch(`/songs/${encodeURIComponent(song.id)}.notes`);
    if (!reply.ok) throw Error('This song could not be loaded.');
    cache.set(song.id, PianoSignal.parse(new Uint8Array(await reply.arrayBuffer())));
    if (cache.size > 40) cache.delete(cache.keys().next().value);
  }
  return cache.get(song.id);
}
// The other instruments of a song that isn't piano alone. Decoded for each use, because decoded audio is large.
let decoded = null;
const bytes = new Map(),
  decoder = new OfflineAudioContext(1, 1, 44100);
async function backingBytes(song) {
  if (!song.backing) return null;
  if (!bytes.has(song.id)) {
    const reply = await fetch(`/songs/${encodeURIComponent(song.id)}.band?v=${song.backing}`);
    if (!reply.ok) throw Error('This song could not be loaded.');
    bytes.set(song.id, await reply.arrayBuffer());
    if (bytes.size > 12) bytes.delete(bytes.keys().next().value);
  }
  return bytes.get(song.id);
}
async function backingFor(song) {
  if (!band) return null;
  const data = await backingBytes(song).catch(() => null); // the piano plays on its own if this won't load
  if (!data) return null;
  if (decoded?.id !== song.id) {
    // kept for the latest song, so pausing and seeking stay quick
    const size = new DataView(data).getUint32(0, true),
      head = JSON.parse(new TextDecoder().decode(new Uint8Array(data, 4, size)));
    const all = new Float32Array(Math.ceil(head.seconds * 44100)),
      fade = Math.round(head.overlap * 2 * 44100);
    let offset = 4 + size;
    for (const [k, bytes] of head.sizes.entries()) {
      const x = (await decoder.decodeAudioData(data.slice(offset, (offset += bytes)))).getChannelData(0);
      const begin = Math.round(Math.max(0, k * head.part - head.overlap) * 44100),
        end = Math.min(x.length, Math.round(((k + 1) * head.part + head.overlap) * 44100) - begin, all.length - begin);
      const out = k < head.sizes.length - 1 ? end - fade : end;
      for (let i = 0; i < end; i++)
        all[begin + i] += x[i] * (k && i < fade ? i / fade : 1) * (i >= out ? (end - i) / fade : 1);
    }
    decoded = { id: song.id, all };
  }
  return { backing: decoded.all, shift };
}
function swap(url, loop = false) {
  const old = audio.src;
  audio.loop = loop;
  audio.src = url;
  if (old.startsWith('blob:') && old !== idle) URL.revokeObjectURL(old);
  return audio.play();
}
const position = () =>
  !current ? 0 : playing ? Math.max(current.from, current.from + (audio.currentTime - LEAD) * 1000) : paused;
// Keys sounding just before or after now: the new signal lifts them first, so nothing stays stuck down.
function sounding() {
  if (!current) return [];
  const now = position();
  return [...new Set([-600, 0, 400].flatMap(d => stateAt(current.events, now + d).held))];
}
// iOS only lets audio start inside a tap, so an idle signal repeats while the song is prepared.
let idle;
const idleReady = urgent({ lead: 1.3, seconds: 8 }).then(url => (idle = url));
function unlock() {
  if (!playing && idle && (audio.paused || audio.src !== idle)) swap(idle, true).catch(() => {});
}
const rest = () => {
  if (audio.src === idle) audio.pause();
};

async function play(song, from = 0, tries = 0) {
  const mine = ++turn,
    release = sounding();
  pending = song.id === 'test' ? null : { song, from };
  want = true;
  interrupted = false;
  unlock();
  buttons();
  say('Getting ready…');
  try {
    const events = await eventsFor(song);
    const url = await urgent({
      events,
      from,
      release,
      loud,
      lead: LEAD,
      seconds: song.seconds,
      ...(await backingFor(song)),
    });
    if (mine !== turn) return URL.revokeObjectURL(url);
    start(song, events, from, url);
  } catch (error) {
    if (mine !== turn) return;
    if (tries > 0) return step(1, tries - 1); // the radio skips a song that won't load
    pending = null;
    const problem = navigator.onLine
      ? error.message || 'Something went wrong. Try another song.'
      : 'No internet connection.';
    if (playing) {
      setTimeout(() => {
        if (mine === turn && playing) say('Playing');
      }, 5000);
      return say(problem);
    } // the song that is on carries on
    stopped(from);
    rest();
    say(problem);
  }
}
function start(song, events, from, url) {
  current = { song, events, from };
  playing = want = true;
  pending = null;
  interrupted = false;
  live = url;
  swap(url).catch(error => {
    if (error.name !== 'AbortError') {
      stopped(from);
      say('Tap play to start.');
    }
  });
  show();
  prepare();
}
function pause() {
  if (!want && !playing) return;
  turn++;
  interrupted = false;
  const now = position(),
    keys = sounding();
  stopped(now);
  say('Paused');
  if (!current) return rest();
  // Let go of the keys and pedal, twice in case the piano misses the first. Built here, so it starts at once.
  const signal = PianoSignal.encode({
    release: keys,
    events: keys.flatMap((key, i) => [i ? 0 : 400, key, 0]),
    lead: 0.6,
  });
  swap(address(signal)).catch(() => {});
}
function stopped(ms) {
  paused = ms;
  playing = want = false;
  remember();
  show();
}
function remember() {
  if (current && current.song.id !== 'test') save('last', { id: current.song.id, ms: Math.round(position()) });
}
const toggle = () =>
  want
    ? pause()
    : pending
      ? play(pending.song, pending.from)
      : current && current.song.id !== 'test'
        ? play(current.song, paused)
        : step(1);

// ---- queue
function mix(list) {
  const a = [...list];
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}
function fill(first) {
  const list = songsIn(source); // a search finds a song; the radio then carries on with the collection
  queue = shuffle ? mix(list) : list;
  if (first) {
    if (shuffle) queue = [first, ...queue.filter(s => s !== first)];
    at = Math.max(0, queue.indexOf(first));
    if (!queue.includes(first)) {
      queue.unshift(first);
      at = 0;
    }
  } else at = -1;
  prepare();
}
const upcoming = by => (queue.length ? queue[(at + by + queue.length * 2) % queue.length] : null);
function step(by, tries = 0) {
  if (!queue.length) fill();
  const song = upcoming(by);
  if (!song) return say('No songs here yet.');
  at = queue.indexOf(song);
  play(song, 0, tries);
}
const mixNow = () => [loud, shift, band].join(); // what a prepared song depends on
async function prepare() {
  const song = upcoming(1);
  next();
  if (!playing || !song || (ready?.song === song && ready.mix === mixNow())) return;
  if (ready) URL.revokeObjectURL(ready.url);
  ready = null;
  const mine = (prepare.turn = (prepare.turn ?? 0) + 1),
    level = loud,
    mix = mixNow();
  try {
    const events = await eventsFor(song),
      url = await ahead({ events, loud: level, lead: LEAD, seconds: song.seconds, ...(await backingFor(song)) });
    if (mine === prepare.turn) ready = { song, events, url, mix };
    else URL.revokeObjectURL(url);
    for (let i = 2; i < 10 && mine === prepare.turn; i++) {
      await eventsFor(upcoming(i));
      if (i < 5 && band) await backingBytes(upcoming(i)).catch(() => {});
    } // keeps going if the internet drops
  } catch {}
}
// A locked phone suspends a page whose audio has finished. So the next song replaces this one during the
// quiet tail of its signal, after every key is released, and the audio never reaches its end.
function advance() {
  if (!playing) return;
  if (current.song.id === 'test') {
    stopped(0);
    current = null;
    audio.pause();
    show();
    return say('Did three notes play and ring together?');
  }
  if (stopAt !== null && Date.now() >= stopAt) {
    stopAt = null;
    $('timer').value = '';
    stopped(0);
    audio.pause();
    return say('Stopped by the timer');
  }
  const song = upcoming(1);
  if (song && ready?.song === song) {
    const r = ready;
    ready = null;
    turn++;
    at = queue.indexOf(song);
    start(r.song, r.events, 0, r.url);
  } else {
    playing = false;
    swap(idle, true).catch(() => {});
    step(1, 5);
  }
}
let noted = 0;
audio.ontimeupdate = () => {
  if (!playing || audio.src !== live) return;
  if (audio.duration - audio.currentTime < 0.5) return advance();
  if (Math.abs(audio.currentTime - noted) > 5) {
    noted = audio.currentTime;
    remember();
  }
};
audio.onended = advance;
// Calls, unplugging or losing Bluetooth pause the audio without asking us, and the phone may resume it later.
const lost = () => {
  const now = position();
  turn++;
  stopped(now);
  interrupted = true;
  say('Paused');
};
audio.onpause = () => {
  if (playing && audio.paused && !audio.ended && audio.readyState > 2) lost();
};
audio.onplaying = () => {
  if (audio.src !== live || !current) return;
  if (interrupted) {
    playing = want = true;
    interrupted = false;
    show();
    prepare();
  }
  if (!playing) return; // paused before the song was heard
  say('Playing');
  where();
};
document.addEventListener('visibilitychange', () => {
  if (document.hidden) remember();
  else if (playing && audio.paused) lost();
  else tick();
});
addEventListener('pagehide', remember);
