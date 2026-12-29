// The player on screen: title, buttons, progress, the keyboard and the lock screen.
'use strict';
function say(text) {
  $('state').textContent = text;
  $('ministate').textContent = text === 'Playing' ? (current?.song.composer ?? '') : text;
  $('verdict').textContent = $('help').open ? text : '';
  if (!current && pending) {
    $('minititle').textContent = pending.song.title;
    $('mini').hidden = false;
  } // the first song is on its way
}
// Tells the lock screen how far along the song is.
function where() {
  try {
    navigator.mediaSession.setPositionState({
      duration: current.song.seconds,
      position: Math.min(position() / 1000, current.song.seconds),
      playbackRate: current.speed ?? 1,
    });
  } catch {}
}
function next() {
  const coming = [];
  for (let i = 1; i <= Math.min(Math.max(8, waiting.length + 3), queue.length - 1); i++) coming.push(upcoming(i));
  $('after').hidden = !coming.length;
  $('from').textContent = `from ${nameOf(source.id)}`;
  $('from').href = linkTo(source);
  $('upnext').replaceChildren(
    ...coming.map(song => {
      const li = document.createElement('li'),
        go = document.createElement('button');
      go.append(
        Object.assign(document.createElement('b'), { textContent: song.title }),
        make('small', { textContent: (waiting.includes(song) ? 'Queued · ' : '') + credit(song) }),
      );
      go.onclick = () => {
        at = queue.indexOf(song);
        play(song);
      };
      li.append(go);
      return li;
    }),
  );
  for (const li of $('list').children) queued(li.querySelector('.queue'), li.dataset.id);
}
function buttons() {
  for (const g of document.querySelectorAll('.glyph'))
    g.setAttribute('d', want ? 'M6.5 5h4v14h-4zM13.5 5h4v14h-4z' : 'M8 4.5v15l12-7.5z');
  for (const id of ['play', 'miniplay']) $(id).setAttribute('aria-label', want ? 'Pause' : 'Play');
  if ('mediaSession' in navigator) navigator.mediaSession.playbackState = want ? 'playing' : 'paused';
  showAlign();
}
// A name that leads to its view, if it has one.
function naming(a, text, id) {
  a.textContent = text;
  if (id) a.href = linkTo({ id });
  else a.removeAttribute('href');
}
// Names with commas between them, each leading to its view.
function linked(names, kind) {
  return each(names).flatMap((name, i) => {
    const a = make('a');
    naming(a, name, kind && kind + name);
    return i ? [', ', a] : [a];
  });
}
function show() {
  const song = current?.song;
  const real = song && song.id !== 'test';
  $('minititle').textContent = song?.title ?? 'Choose some music';
  naming($('title').firstChild, $('minititle').textContent, real && 'song:' + song.id);
  $('mini').hidden = !song && !pending;
  $('composer').replaceChildren(...linked(song?.composer || '\u00a0', real && 'artist:'));
  $('performer').hidden = !real || !guest(song);
  $('performer').replaceChildren('Performed by ', ...linked(guest(song ?? {}), 'performer:'));
  $('share').hidden = !real;
  showAbout(real ? song : null);
  follow();
  buttons();
  $('alignsong').hidden = !song?.backing || virtual();
  showMixer();
  $('videolink').hidden = !song?.youtube;
  $('videolink').href = `https://www.youtube.com/watch?v=${song?.youtube}`;
  $('songlink').hidden = !song?.spotify;
  $('songlink').href = `https://open.spotify.com/track/${song?.spotify}`;
  $('seek').disabled = !song;
  $('seek').max = song?.seconds ?? 1;
  $('length').textContent = clock(song?.seconds ?? 0);
  $('love').setAttribute('aria-pressed', !!song && loved.has(song.id));
  $('love').disabled = !song || song.id === 'test';
  for (const li of $('list').children) li.setAttribute('aria-current', li.dataset.id === song?.id);
  if ('mediaSession' in navigator && song) {
    navigator.mediaSession.metadata = new MediaMetadata({
      title: song.title,
      artist: credit(song),
      album: 'Piano radio',
      artwork: [{ src: '/icon.png', sizes: '512x512', type: 'image/png' }],
    });
    where();
  }
  lit = { index: 0, time: 0, keys: new Map(), last: -1 };
  tick();
}
// What is heard of a song with a backing: the piano, and the voice, the band or an undivided backing.
const audible = song => [
  ...(hear === 'backing' ? [] : ['piano']),
  ...(hear === 'piano' ? [] : !song.voice ? ['backing'] : parts === 'all' ? ['voice', 'band'] : [parts]),
];
// A button for each of these, and the loudness of the piano and of the backing.
function showMixer() {
  const { backing, voice, part = 'Backing' } = current?.song ?? {},
    on = backing ? audible(current.song) : [],
    both = !!backing && speed === 1; // at another speed the piano plays alone
  $('hear').hidden = !backing;
  for (const b of $('hear').children) {
    b.hidden = b.value !== 'piano' && !!voice === (b.value === 'backing');
    b.disabled = !both;
    b.setAttribute('aria-pressed', both ? on.includes(b.value) : b.value === 'piano');
  }
  $('hear').lastElementChild.textContent = $('backing').firstElementChild.textContent = part;
  $('backing').hidden = !both || hear === 'piano';
  $('airrow').hidden = $('backing').hidden || !virtual();
  $('airrow').firstElementChild.textContent = `${part} reverb`;
  $('airvalue').textContent = $('air').value > 0 ? `${Math.round($('air').value * 100)}%` : 'Off';
  paint($('air'));
  $('pianorow').hidden = both && hear === 'backing';
  $('loudvalue').textContent = `${Math.round($('loud').value * 100)}%`;
  paint($('loud'));
}
// PianoDisc or the virtual piano, and what each needs.
function showOutput() {
  for (const b of $('outputs').children) b.setAttribute('aria-pressed', b.value === output);
  $('discpane').hidden = virtual();
  $('virtualpane').hidden = !virtual();
  for (const b of $('instruments').children) b.setAttribute('aria-pressed', b.value === instrument);
  $('swayrow').hidden = $('rhodescredit').hidden = !electric();
  $('grandcredit').hidden = electric();
  $('mellow').textContent = electric() ? 'Mellow' : 'Felt';
  $('test').hidden = virtual();
  $('homehint').hidden = navigator.standalone !== false; // only iPhones say, and only in Safari itself
  $('align').hidden = virtual() || !songs.some(s => s.backing);
  $('connect').textContent = virtual() ? 'Virtual piano' : 'Connect piano';
  $('sound').textContent = virtual() ? 'Virtual piano' : 'PianoDisc';
  showReverb();
  showMixer();
  showDownloads();
}
function showReverb() {
  $('wetvalue').textContent = $('wet').value > 0 ? `${Math.round($('wet').value * 100)}%` : 'Off';
  $('decayvalue').textContent = `${Number($('decay').value).toFixed(1)} s`;
  const color = Number($('timbre').value),
    much = Math.abs(color) < 1 ? `${Math.abs(color) * 100}% ` : '';
  $('timbre').setAttribute(
    'aria-valuetext',
    color ? much + (color < 0 ? $('mellow').textContent.toLowerCase() : 'bright') : 'Natural',
  );
  $('swayvalue').textContent = $('sway').value > 0 ? `${Math.round($('sway').value * 100)}%` : 'Off';
  paint($('sway'));
  paint($('timbre'));
  paint($('wet'));
  paint($('decay'));
}
// What is on this phone: marks on the songs, and the buttons to add or remove.
function showDownloads() {
  document.body.classList.toggle('offline', !online());
  for (const li of $('list').children) saving(li);
  const list = view && view !== 'artists' ? songsIn({ id: view }) : [],
    here = list.filter(kept).length,
    all = !!list.length && list.every(s => wanted.has(s.id));
  $('keep').hidden = !list.length || view.startsWith('song:') || !globalThis.caches;
  $('keep').setAttribute('aria-pressed', all);
  $('keep').setAttribute('aria-label', `${all ? 'Remove download of' : 'Download'} ${$('name').textContent}`);
  $('kept').textContent = !all ? '' : here < list.length ? ` · ${here} downloaded` : ' · Downloaded';
  $('fetching').textContent = fetching ? `Downloading ${songCount(fetching.of - fetching.done)}…` : trouble;
  $('fetching').hidden = !fetching && !trouble;
  const { name, share } = packs[instrument];
  $('pack').hidden = !globalThis.caches;
  $('pack').disabled = share !== null;
  $('pack').textContent =
    share !== null
      ? `Downloading… ${Math.round(share * 100)}%`
      : packKept(instrument)
        ? 'Remove from this phone'
        : `Download the ${name} (${electric() ? 10 : 46} MB)`;
  $('packstate').textContent = packKept(instrument)
    ? `The ${name} is on this phone, and plays without internet.`
    : trouble || `Download the ${name} once to start songs sooner and play without internet.`;
}
function saving(li) {
  const song = songs.find(s => s.id === li.dataset.id),
    button = li.querySelector('.keep'),
    state = !song || !wanted.has(song.id) ? 'no' : kept(song) ? 'yes' : 'coming';
  li.classList.toggle('away', !!song && !reachable(song));
  if (button.dataset.state === state) return;
  button.dataset.state = state;
  button.setAttribute('aria-pressed', state !== 'no');
  button.setAttribute('aria-label', `${state === 'no' ? 'Download' : 'Remove download of'} ${song.title}`);
  button.replaceChildren(icon(state === 'yes' ? DONE : DOWN));
}
const DOWN = 'M11 4h2v8.200l3.300-3.300 1.400 1.400L12 16l-5.700-5.700 1.400-1.400 3.300 3.300zM5 18h14v2H5z',
  DONE =
    'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zm-1.500 13.200L6.800 12.500l1.400-1.400 2.300 2.300 5.300-5.300 1.400 1.400z';
function love(id) {
  loved.has(id) ? loved.delete(id) : loved.add(id);
  save('loved', [...loved]);
  if (view === 'loved') list();
  else if (!view) home();
  for (const li of $('list').children) if (li.dataset.id === id) heart(li.lastChild, id);
  $('love').setAttribute('aria-pressed', loved.has(current?.song.id));
}
function queued(button, id) {
  const on = waiting.some(s => s.id === id);
  if (button.getAttribute('aria-pressed') !== String(on))
    button.replaceChildren(
      icon(
        'M3 5h14v2H3zM3 10h14v2H3zM3 15h7v2H3z' +
          (on
            ? 'M12.500 17.500l1.400-1.400 2.600 2.600 4.600-4.600 1.400 1.400-6 6z'
            : 'M16 14h2v3h3v2h-3v3h-2v-3h-3v-2h3z'),
      ),
    );
  button.setAttribute('aria-pressed', on);
  button.disabled = id === (pending?.song ?? current?.song)?.id;
}
function heart(button, id) {
  const on = loved.has(id);
  button.textContent = on ? '♥' : '♡';
  button.setAttribute('aria-pressed', on);
}

// ---- keyboard and progress
const black = new Set([1, 3, 6, 8, 10]),
  canvas = $('keys'),
  pen = canvas.getContext('2d');
let lit = { index: 0, time: 0, keys: new Map(), last: -1 },
  drawn = '';
function draw() {
  const w = canvas.clientWidth,
    h = canvas.clientHeight,
    dpr = Math.min(devicePixelRatio || 1, 2);
  const sign = w + '|' + h + '|' + [...lit.keys].join();
  if (sign === drawn) return;
  drawn = sign;
  if (canvas.width !== Math.round(w * dpr)) {
    canvas.width = Math.round(w * dpr);
    canvas.height = Math.round(h * dpr);
  }
  pen.setTransform(dpr, 0, 0, dpr, 0, 0);
  const kw = w / 52,
    tint = v => `rgb(${179 + Math.round(v * 0.6)} ${32 + Math.round(v * 0.6)} ${47 + Math.round(v * 0.5)})`;
  let x = 0;
  const top = [];
  pen.fillStyle = '#141213';
  pen.fillRect(0, 0, w, h);
  for (let k = 21; k <= 108; k++) {
    if (black.has(k % 12)) {
      top.push([k, x]);
      continue;
    }
    pen.fillStyle = lit.keys.has(k) ? tint(lit.keys.get(k)) : '#f6f0e4';
    pen.fillRect(x + 0.4, 5, kw - 0.8, h - 5);
    x += kw;
  }
  for (const [k, x] of top) {
    pen.fillStyle = lit.keys.has(k) ? tint(lit.keys.get(k)) : '#141213';
    pen.fillRect(x - kw * 0.32, 5, kw * 0.64, h * 0.6);
  }
  pen.fillStyle = '#b3202f';
  pen.fillRect(0, 0, w, 5); // the felt strip behind the keys
}
let dragging = false;
function tick() {
  const now = position(),
    s = now / 1000;
  if (current) {
    if (now < lit.last) lit = { index: 0, time: 0, keys: new Map(), last: -1 };
    const e = current.events;
    lit.last = now;
    while (playing && lit.index < e.length && lit.time + e[lit.index] <= now) {
      lit.time += e[lit.index];
      const k = e[lit.index + 1],
        v = e[lit.index + 2];
      lit.index += 3;
      if (k !== 192) v ? lit.keys.set(k, v) : lit.keys.delete(k);
    }
    if (!playing) lit.keys.clear();
    if (!dragging) {
      $('seek').value = s;
      paint($('seek'));
      $('bar').style.width = `${Math.min(s / current.song.seconds, 1) * 100}%`;
    }
    $('elapsed').textContent = clock(dragging ? $('seek').value : Math.min(s, current.song.seconds));
  }
  draw();
}
const paint = r => r.style.setProperty('--fill', `${((r.value - r.min) / (r.max - r.min)) * 100}%`);
(function frame() {
  if (playing) tick();
  requestAnimationFrame(frame);
})();
new ResizeObserver(() => {
  drawn = '';
  draw();
}).observe(canvas);
