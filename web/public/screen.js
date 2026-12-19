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
      playbackRate: 1,
    });
  } catch {}
}
function next() {
  const coming = [];
  for (let i = 1; i <= Math.min(8, queue.length - 1); i++) coming.push(upcoming(i));
  $('after').hidden = !coming.length;
  $('upnext').replaceChildren(
    ...coming.map(song => {
      const li = document.createElement('li'),
        go = document.createElement('button');
      go.append(
        Object.assign(document.createElement('b'), { textContent: song.title }),
        Object.assign(document.createElement('small'), { textContent: song.composer }),
      );
      go.onclick = () => {
        at = queue.indexOf(song);
        play(song);
      };
      li.append(go);
      return li;
    }),
  );
}
function buttons() {
  for (const g of document.querySelectorAll('.glyph'))
    g.setAttribute('d', want ? 'M6.5 5h4v14h-4zM13.5 5h4v14h-4z' : 'M8 4.5v15l12-7.5z');
  for (const id of ['play', 'miniplay']) $(id).setAttribute('aria-label', want ? 'Pause' : 'Play');
  if ('mediaSession' in navigator) navigator.mediaSession.playbackState = want ? 'playing' : 'paused';
}
function show() {
  const song = current?.song;
  $('title').textContent = $('minititle').textContent = song?.title ?? 'Choose some music';
  $('mini').hidden = !song && !pending;
  $('composer').textContent = song?.composer || '\u00a0';
  buttons();
  $('band').hidden = !song?.backing;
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
      artist: song.composer,
      album: 'Piano radio',
      artwork: [{ src: '/icon.png', sizes: '512x512', type: 'image/png' }],
    });
    where();
  }
  lit = { index: 0, time: 0, keys: new Map(), last: -1 };
  tick();
}
function love(id) {
  loved.has(id) ? loved.delete(id) : loved.add(id);
  save('loved', [...loved]);
  if (view === 'loved') list();
  else if (!view) home();
  for (const li of $('list').children) if (li.dataset.id === id) heart(li.lastChild, id);
  $('love').setAttribute('aria-pressed', loved.has(current?.song.id));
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
