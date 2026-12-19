// Controls and starting up.
'use strict';
$('play').onclick = $('miniplay').onclick = toggle;
$('next').onclick = $('mininext').onclick = () => step(1);
$('start').onclick = () => begin({ id: view, mood, sort });
for (const m of ['', 'calm', 'flowing', 'lively']) {
  const b = make('button', { value: m, textContent: m ? nameOf('mood:' + m) : 'All' });
  b.onclick = () => {
    mood = m;
    list();
  };
  $('moods').append(b);
}
$('sort').onchange = () => {
  sort = $('sort').value;
  list();
};
$('back').onclick = () => {
  if (depth()) return history.back();
  history.replaceState(null, '', location.pathname);
  route();
  scrollTo(0, 0);
};
// The full player covers the songs on a phone and sits beside them on a wide screen. Back closes it.
const narrow = matchMedia('(max-width: 899px)');
function reveal(on) {
  document.body.classList.toggle('player', on);
  $('now').inert = narrow.matches && !on;
  document.querySelector('main').inert = $('mini').inert = narrow.matches && on;
}
function openPlayer() {
  if (!narrow.matches || document.body.classList.contains('player')) return;
  history.pushState({ depth: depth() + 1, player: true }, '');
  reveal(true);
  $('close').focus({ preventScroll: true });
}
$('open').onclick = openPlayer;
$('close').onclick = () => history.back();
history.scrollRestoration = 'manual';
addEventListener('popstate', () => {
  const was = document.body.classList.contains('player');
  reveal(narrow.matches && !!history.state?.player);
  if (was) $('open').focus({ preventScroll: true });
  if (was || history.state?.player) return; // the songs behind the player haven't changed
  route();
  scrollTo(0, history.state?.y ?? 0);
});
narrow.onchange = () => reveal(document.body.classList.contains('player'));
if (history.state?.player) history.replaceState({ depth: depth() }, '');
reveal(false);
$('connect').onclick = () => {
  $('verdict').textContent = '';
  $('help').showModal();
};
$('done').onclick = () => $('help').close();
$('timer').value = '';
$('timer').onchange = () => {
  const v = $('timer').value;
  stopAt = v === '' ? null : Date.now() + v * 60000;
};
$('prev').onclick = () => (position() > 5000 && current && current.song.id !== 'test' ? play(current.song) : step(-1));
$('shuffle').setAttribute('aria-pressed', shuffle);
$('shuffle').onclick = () => {
  shuffle = !shuffle;
  save('shuffle', shuffle);
  $('shuffle').setAttribute('aria-pressed', shuffle);
  fill(current?.song.id === 'test' ? null : current?.song);
};
$('band').onclick = () => {
  band = !band;
  save('band', band);
  $('band').setAttribute('aria-pressed', band);
  if (want && (pending?.song ?? current?.song)?.backing)
    play(pending?.song ?? current.song, pending ? pending.from : position());
  else prepare();
};
$('band').setAttribute('aria-pressed', band);
$('love').onclick = () => current && love(current.song.id);
$('seek').oninput = () => {
  dragging = true;
  paint($('seek'));
  $('elapsed').textContent = clock($('seek').value);
};
$('seek').onchange = () => {
  dragging = false;
  const ms = $('seek').value * 1000;
  if (want) play(current.song, ms);
  else {
    pending = null;
    paused = ms;
    remember();
    tick();
  }
};
$('loud').value = loud;
paint($('loud'));
$('loud').oninput = () => paint($('loud'));
$('loud').onchange = () => {
  loud = Number($('loud').value);
  save('loud', loud);
  if (want) play(pending?.song ?? current.song, pending ? pending.from : position());
};
const lag = () => {
  $('lagvalue').textContent = shift ? `${Math.abs(shift) / 1000} s ${shift > 0 ? 'later' : 'earlier'}` : 'in step';
};
$('lag').value = shift;
paint($('lag'));
lag();
$('lag').oninput = () => {
  paint($('lag'));
  shift = Number($('lag').value);
  lag();
};
$('lag').onchange = () => {
  save('shift', shift);
  if (want) play(pending?.song ?? current.song, pending ? pending.from : position());
};
$('search').oninput = list;
$('test').onclick = () =>
  play({ id: 'test', title: 'Piano test', composer: 'Three notes, ringing together', seconds: 6 });
cache.set(
  'test',
  [0, 192, 127, 300, 60, 64, 250, 60, 0, 150, 64, 64, 250, 64, 0, 150, 67, 64, 250, 67, 0, 3500, 192, 0],
);
if (navigator.audioSession)
  try {
    navigator.audioSession.type = 'playback';
  } catch {} // keep playing when locked or on silent
if ('mediaSession' in navigator)
  for (const [action, run] of Object.entries({
    play: () => want || toggle(),
    pause,
    nexttrack: () => step(1),
    previoustrack: () => $('prev').onclick(),
    stop: pause,
    seekto: e => {
      if (!current) return;
      const ms = e.seekTime * 1000;
      if (want) play(current.song, ms);
      else {
        pending = null;
        paused = ms;
        remember();
        tick();
        where();
      }
    },
  }))
    try {
      navigator.mediaSession.setActionHandler(action, run);
    } catch {}
addEventListener('keydown', e => {
  if (e.code === 'Space' && !/INPUT|BUTTON|SELECT/.test(e.target.tagName)) {
    e.preventDefault();
    toggle();
  }
});

if (!saved('opened', false)) {
  $('help').showModal();
  save('opened', true);
}
Promise.all([
  fetch('/songs/catalog.json').then(r => {
    if (!r.ok) throw 0;
    return r.json();
  }),
  fetch('/songs/playlists.json')
    .then(r => r.json())
    .catch(() => ({})),
  idleReady,
])
  .then(([all, links]) => {
    songs = all;
    spotify = links;
    for (const s of songs) s.key = plain(`${s.title} ${s.composer}`);
    $('lagbox').hidden = !songs.some(s => s.backing);
    if (!songsIn(source).length) source = { id: 'all' };
    route();
    $('play').disabled = false;
    const last = saved('last', null),
      song = last && songs.find(s => s.id === last.id);
    if (!song) return fill();
    fill(song);
    eventsFor(song)
      .then(events => {
        // offer the song that was on last time
        if (current || turn) return;
        current = { song, events, from: 0 };
        paused = last.ms;
        show();
        say('Press play to carry on');
      })
      .catch(() => {});
  })
  .catch(() => {
    $('note').textContent = 'The songs didn’t load. Check your connection and refresh.';
  });
draw();
