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
  if (song.events) return song.events;
  if (song === current?.song) return current.events;
  if (!cache.has(song.id)) {
    const reply = await load(notesOf(song));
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
    const reply = await load(bandOf(song));
    if (!reply.ok) throw Error('This song could not be loaded.');
    bytes.set(song.id, await reply.arrayBuffer());
    if (bytes.size > 12) bytes.delete(bytes.keys().next().value);
  }
  return bytes.get(song.id);
}
// 'all' of a backing, or only its 'voice' or 'band' where it has them apart: song.voice is the voice's part of the sound.
const partsOf = song => (song.voice ? parts : 'all'),
  portion = song => ({ all: 1, voice: song.voice, band: 1 - song.voice })[partsOf(song)];
// One file holds a backing in short pieces, all of the first track and then all of the second. build.py writes it.
async function decode(data, wanted) {
  const size = new DataView(data).getUint32(0, true),
    head = JSON.parse(new TextDecoder().decode(new Uint8Array(data, 4, size)));
  // 16-bit, because a long song would take twice the memory otherwise.
  const all = [0, 1].map(() => new Int16Array(Math.ceil(head.seconds * 44100))),
    fade = Math.round(head.overlap * 2 * 44100);
  let offset = 4 + size;
  for (const [name, sizes] of [
    ['voice', head.sizes], // or the whole backing
    ['band', head.band ?? []],
  ])
    for (const [k, bytes] of sizes.entries()) {
      const piece = [offset, (offset += bytes)];
      if (wanted !== 'all' && wanted !== name) continue;
      const sound = await decoder.decodeAudioData(data.slice(...piece));
      const begin = Math.round(Math.max(0, k * head.part - head.overlap) * 44100),
        end = Math.min(
          sound.length,
          Math.round(((k + 1) * head.part + head.overlap) * 44100) - begin,
          all[0].length - begin,
        );
      const out = k < sizes.length - 1 ? end - fade : end;
      for (const [c, side] of all.entries()) {
        const x = sound.getChannelData(Math.min(c, sound.numberOfChannels - 1));
        for (let i = 0; i < end; i++) {
          const v = x[i] * 32767 * (k && i < fade ? i / fade : 1) * (i >= out ? (end - i) / fade : 1);
          side[begin + i] = Math.max(-32767, Math.min(32767, side[begin + i] + v));
        }
      }
    }
  return all;
}
async function backingFor(song, rate) {
  if (song.clicks) return { backing: song.clicks, shift, level };
  if (hear === 'piano' || rate !== 1) return null; // at another speed the piano plays alone
  const data = await backingBytes(song).catch(() => null); // the piano plays on its own if this won't load
  if (!data) return null;
  const wanted = partsOf(song),
    key = song.id + wanted;
  if (decoded?.key !== key) decoded = { key, all: await decode(data, wanted) }; // the latest, so pausing and seeking stay quick
  return { backing: decoded.all, shift, level };
}
// The notes to play with it: none when only the backing is wanted, and it is there.
const notesWith = (song, events, more) => (hear === 'backing' && song.backing && more?.backing ? [] : events);
function swap(url, loop = false) {
  const old = audio.src;
  audio.loop = loop;
  audio.src = url;
  if (old.startsWith('blob:') && !Object.values(idles).includes(old)) URL.revokeObjectURL(old);
  return audio.play();
}
const position = () =>
  !current
    ? 0
    : playing
      ? Math.max(current.from, current.from + (audio.currentTime - current.lead) * 1000 * current.speed)
      : paused;
// Keys sounding just before or after now: the new signal lifts them first, so nothing stays stuck down.
function sounding() {
  if (!current) return [];
  const now = position();
  return [...new Set([-600, 0, 400].flatMap(d => stateAt(current.events, now + d * (current.speed ?? 1)).held))];
}
// iOS only lets audio start inside a tap, so an idle signal repeats while the song is prepared: silence for headphones.
let idle;
const idles = {},
  idleReady = Promise.all([
    urgent({ lead: 1.3, seconds: 8 }).then(url => (idles.disc = url)),
    VirtualPiano.silence().then(wav => (idles.virtual = URL.createObjectURL(wav))),
  ]).then(() => (idle = idles[output]));
// The song that is on and the next one as the virtual piano plays them, by song and settings, so seeking and
// resuming don't wait. No more than that: ten minutes are 100 MB.
const tapes = new Map();
async function tape(song, events, rate, more) {
  const key = [song.id, mixNow(), rate].join();
  let pcm = tapes.get(key);
  if (!pcm) {
    const { backing } = (await backingFor(song, rate)) ?? {};
    pcm = await VirtualPiano.render(
      {
        events,
        mute: hear === 'backing' && !!backing, // heard alone
        share: song.share,
        portion: portion(song),
        loud,
        speed: rate,
        seconds: song.seconds,
        backing,
        level,
        wet,
        air,
        decay,
        timbre,
        instrument,
        sway: electric() ? sway : 0,
      },
      { key, ...more },
    );
  }
  tapes.delete(key);
  tapes.set(key, pcm);
  if (tapes.size > 2) tapes.delete(tapes.keys().next().value);
  return pcm;
}
const cut = async (pcm, from, rate) => URL.createObjectURL(await VirtualPiano.wav(pcm, from / 1000 / rate));
function unlock() {
  if (!playing && idle && (audio.paused || audio.src !== idle)) swap(idle, true).catch(() => {});
}
const rest = () => {
  if (audio.src === idle) audio.pause();
};

// Plays a song from `from` ms, or with null from wherever the song that is on has got to by then.
async function play(song, from = 0, tries = 0) {
  const mine = ++turn,
    release = sounding();
  const moving = from === null;
  if (moving) from = position();
  pending = song.id === 'test' && song !== beats ? null : { song, from, moving };
  want = true;
  interrupted = false;
  place();
  unlock();
  buttons();
  say('Getting ready…');
  const rate = song.id === 'test' ? 1 : speed;
  try {
    const events = await eventsFor(song);
    let url;
    if (virtual()) {
      const pcm = await tape(song, events, rate, {
        rush: true,
        alive: () => mine === turn,
        progress: share => mine === turn && say(`Getting ready… ${Math.round(share * 100)}%`),
      });
      if (mine !== turn) return;
      if (moving && playing) from = position();
      url = await cut(pcm, from, rate);
    } else {
      const more = await backingFor(song, rate);
      url = await urgent({
        events: notesWith(song, events, more),
        from,
        release,
        loud,
        speed: rate,
        lead: LEAD,
        seconds: song.seconds,
        ...more,
      });
    }
    if (mine !== turn) return URL.revokeObjectURL(url);
    start(song, events, from, url, rate);
  } catch (error) {
    if (mine !== turn) return;
    if (tries > 0) return step(1, tries - 1); // the radio skips a song that won't load
    pending = null;
    const problem = online() ? error.message || 'Something went wrong. Try another song.' : 'No internet connection.';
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
function start(song, events, from, url, rate) {
  place();
  current = { song, events, from, speed: rate, lead: virtual() ? 0 : LEAD };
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
  if (pending?.moving) pending = null; // resume where it stopped, with the new settings
  if (!current) return rest();
  if (virtual()) return audio.pause();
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
// Something about the sound changed, so the song that is on is made again and carries on from the same place.
function replay() {
  const song = pending?.song ?? current?.song;
  if (!want || !song) return prepare();
  play(song, pending ? (pending.moving ? null : pending.from) : virtual() && playing ? null : position());
}
// PianoDisc or the virtual piano. The music stops, because the listener has something to connect or put on.
function setOutput(to) {
  if (to === output) return;
  pause();
  output = to;
  save('output', output);
  level = saved(levelKey(), 1);
  idle = idles[output] ?? idle;
  pending = null;
  if (ready) URL.revokeObjectURL(ready.url);
  ready = null;
  if (current) say('Press play to carry on');
  show();
  showOutput();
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
  const all = songsIn(source),
    near = all.filter(reachable),
    list = near.length ? near : all; // a search finds a song; the radio then carries on with the collection
  queue = shuffle ? mix(list) : list;
  if (first) {
    if (shuffle) queue = [first, ...queue.filter(s => s !== first)];
    at = Math.max(0, queue.indexOf(first));
    if (!queue.includes(first)) {
      queue.unshift(first);
      at = 0;
    }
  } else at = -1;
  place();
  prepare();
}
// Puts the queued songs right after the current one, also when the listener has just jumped past them.
function place() {
  const now = queue[at];
  waiting = waiting.filter(s => s !== now);
  if (!waiting.length) return;
  queue = queue.filter(s => !waiting.includes(s));
  at = now ? queue.indexOf(now) : -1;
  queue.splice(at + 1, 0, ...waiting);
}
function enqueue(song) {
  if (waiting.includes(song)) {
    waiting = waiting.filter(s => s !== song);
    if (shuffle) {
      // back to somewhere among the rest
      queue.splice(queue.indexOf(song), 1);
      const first = at + 1 + waiting.length;
      if (songsIn(source).includes(song))
        queue.splice(first + Math.floor(Math.random() * (queue.length - first + 1)), 0, song);
    } else return fill(queue[at]);
  } else {
    waiting.push(song);
    place();
  }
  prepare();
}
// The song `by` places on, passing over songs that can't be had without internet.
function upcoming(by) {
  const place = n => queue[(((at + n) % queue.length) + queue.length) % queue.length];
  if (!queue.length) return null;
  if (online()) return place(by);
  let left = Math.abs(by);
  for (let n = 1; n <= queue.length; n++)
    if (reachable(place(n * Math.sign(by))) && !--left) return place(n * Math.sign(by));
  return place(by);
}
function step(by, tries = 0) {
  if (!queue.length) fill();
  const song = upcoming(by);
  if (!song) return say('No songs here yet.');
  at = queue.indexOf(song);
  play(song, 0, tries);
}
const mixNow = () =>
  (virtual()
    ? [output, loud, level, hear, parts, speed, wet, air, decay, timbre, instrument, electric() && sway]
    : [output, loud, shift, level, hear, parts, speed]
  ).join(); // what a prepared song depends on
async function prepare() {
  if (current?.song === beats) return next();
  const song = upcoming(1);
  next();
  if (!playing || !song || (ready?.song === song && ready.mix === mixNow())) return;
  if (ready) URL.revokeObjectURL(ready.url);
  ready = null;
  const mine = (prepare.turn = (prepare.turn ?? 0) + 1),
    firmness = loud,
    rate = speed,
    mix = mixNow();
  try {
    const events = await eventsFor(song),
      more = virtual() ? null : await backingFor(song, rate),
      url = virtual()
        ? await cut(await tape(song, events, rate, { alive: () => mine === prepare.turn }), 0, rate)
        : await ahead({
            events: notesWith(song, events, more),
            loud: firmness,
            speed: rate,
            lead: LEAD,
            seconds: song.seconds,
            ...more,
          });
    if (mine === prepare.turn) ready = { song, events, url, mix, rate };
    else URL.revokeObjectURL(url);
    for (let i = 2; i < 10 && mine === prepare.turn; i++) {
      await eventsFor(upcoming(i));
      if (i < 5 && hear !== 'piano') await backingBytes(upcoming(i)).catch(() => {});
    } // keeps going if the internet drops
  } catch {}
}
// A locked phone suspends a page whose audio has finished. So the next song replaces this one during the
// quiet tail of its signal, after every key is released, and the audio never reaches its end.
function advance() {
  if (!playing) return;
  if (current.song === beats) return void play(beats); // until someone presses Stop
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
    start(r.song, r.events, 0, r.url, r.rate);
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
