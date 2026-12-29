// "Add songs": pasted YouTube links go to the helper on the MacBook (transcribe/adder.py), which finds the songs, has them
// converted and publishes the site again. The helper can only be reached over Tailscale.
'use strict';
const HELPER =
  location.hostname === 'localhost' ? 'http://localhost:4180' : 'https://alexanders-macbook-pro.tail107b9e.ts.net:8443';
const STATES = {
    waiting: 'Waiting to download',
    downloaded: 'Converting',
    solo: 'Converted',
    'with accompaniment': 'Converted, with a backing track',
    'no piano': 'No piano was heard, so it was left out',
    failed: 'Could not be converted',
  },
  STAGES = {
    looking: 'Looking at the links…',
    converting: 'Converting. A song takes about 5 minutes. You can close this page.',
    publishing: 'Converted. Publishing to the site…',
    done: 'Added to the site.',
    failed: 'That didn’t work.',
  };
async function helper(path, body) {
  const reply = await fetch(HELPER + path, {
    signal: AbortSignal.timeout(20000),
    ...(body && { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) }),
  }).catch(() => {
    throw Error('The MacBook can’t be reached. It has to be awake, and this device has to be on Tailscale.');
  });
  const data = await reply.json();
  if (!reply.ok) throw Error(data.error);
  return data;
}
const field = (label, value) => make('input', { value, ariaLabel: label, autocomplete: 'off', spellcheck: false });
// The songs of a request, to correct and choose from.
function review(request) {
  const several = Object.fromEntries(request.playlists.map(p => [p.source, field('Playlist name', p.name)])),
    rows = request.songs.map(song => {
      const on = make('input', { type: 'checkbox', checked: song.add, ariaLabel: `Add ${song.title}` }),
        title = field('Title', song.title),
        composer = field('Artist or composer', song.composer),
        performer = field('Performer', song.performer ?? '');
      const seconds = song.end ? song.end - song.start : song.seconds;
      const li = make(
        'li',
        {},
        on,
        make(
          'div',
          {},
          title,
          make('label', {}, 'Artist or composer', composer),
          make('label', {}, 'Performed by', performer),
          ...(seconds ? [make('small', { textContent: clock(seconds) })] : []),
          ...(song.known
            ? [
                make('small', {
                  className: 'have',
                  textContent: `Already here: ${song.known.title}, ${song.known.composer}`,
                }),
              ]
            : []),
          ...(song.compilation
            ? [
                make('small', {
                  className: 'have',
                  textContent: 'Several pieces in one, without chapters to split it by',
                }),
              ]
            : []),
        ),
      );
      on.onchange = () => count();
      return { li, song, on, title, composer, performer };
    });
  const send = make('button', { className: 'main' }),
    count = () => {
      const n = rows.filter(r => r.on.checked).length;
      send.textContent = n ? `Add ${songCount(n)}` : 'Choose a song';
      send.disabled = !n;
    };
  send.onclick = () =>
    tell(send, '/add', {
      id: request.id,
      songs: rows.map(r => ({
        id: r.song.id,
        add: r.on.checked,
        title: r.title.value,
        composer: r.composer.value,
        performer: r.performer.value,
      })),
      playlists: Object.fromEntries(Object.entries(several).map(([from, name]) => [from, name.value.trim()])),
    });
  count();
  const groups = [...new Set(request.songs.map(s => s.source))].map(from =>
    make(
      'div',
      {},
      ...(several[from]
        ? [make('label', {}, make('b', { textContent: 'Playlist' }), ' (empty for none)', several[from])]
        : []),
      make('ul', {}, ...rows.filter(r => r.song.source === from).map(r => r.li)),
    ),
  );
  return [make('p', { textContent: 'Check the names, and untick what you don’t want.' }), ...groups, send];
}
function progress(request) {
  const rows = (request.songs ?? [])
    .filter(s => s.add)
    .map(song => {
      const state = request.states?.[song.id];
      return make(
        'li',
        {},
        song.library
          ? make('a', {
              href: '/' + linkTo({ id: 'song:' + song.library }),
              textContent: song.title,
              className: 'fresh',
            })
          : make('b', { textContent: song.title }),
        make('small', { textContent: STATES[state] ?? '' }),
      );
    });
  const waiting = request.blocked ? 'YouTube asked for a rest. It carries on by itself within an hour or so.' : '';
  return [
    make('p', { textContent: waiting || STAGES[request.stage] }),
    ...(rows.length ? [make('ul', {}, ...rows)] : []),
    ...(request.trouble ? [make('p', { className: 'bad', textContent: `Trying again: ${request.trouble}` })] : []),
  ];
}
const shown = new Map(); // request id to what was drawn, so names being typed aren't drawn over
function requests(all) {
  const box = $('requests');
  for (const old of Array.from(box.children)) if (!all.some(r => r.id === old.dataset.id)) old.remove();
  for (const [n, request] of all.entries()) {
    let card = [...box.children].find(c => c.dataset.id === request.id);
    const now = JSON.stringify(request);
    if (!card || shown.get(request.id) !== now) {
      shown.set(request.id, now);
      const fresh = make('section', {}, ...(request.stage === 'review' ? review(request) : progress(request)));
      fresh.dataset.id = request.id;
      for (const text of request.problems ?? []) fresh.append(make('p', { className: 'bad', textContent: text }));
      if (!['converting', 'publishing'].includes(request.stage)) {
        const clear = make('button', { textContent: request.stage === 'done' ? 'Clear' : 'Cancel' });
        clear.onclick = () => tell(clear, '/drop', { id: request.id });
        fresh.append(clear);
      }
      if (card) card.replaceWith(fresh);
      card = fresh;
    }
    if (box.children[n] !== card) box.insertBefore(card, box.children[n] ?? null);
  }
}
let asking;
async function refreshRequests() {
  clearTimeout(asking);
  if (!$('adder').open) return;
  let wait = 15000;
  try {
    const all = await helper('/requests');
    requests(all);
    $('addstate').textContent = '';
    if (all.some(r => r.stage === 'looking')) wait = 2000;
  } catch (error) {
    $('addstate').textContent = error.message;
  }
  clearTimeout(asking);
  if ($('adder').open) asking = setTimeout(refreshRequests, wait);
}
async function tell(button, path, body) {
  button.disabled = true;
  try {
    await helper(path, body);
    await refreshRequests();
    return true;
  } catch (error) {
    $('addstate').textContent = error.message;
  } finally {
    button.disabled = false;
  }
}
$('add').onclick = () => {
  $('addstate').textContent = '';
  $('adder').showModal();
  refreshRequests();
};
$('findsongs').onclick = async () => {
  if (await tell($('findsongs'), '/find', { links: $('links').value })) $('links').value = '';
};
$('adddone').onclick = () => $('adder').close();
// Opening a new song needs the new catalog, so the page loads again.
$('requests').addEventListener('click', event => {
  const a = event.target.closest('a.fresh');
  if (!a || songs.some(s => 'song:' + s.id === readLink(a.hash).id)) return void (a && $('adder').close());
  event.preventDefault();
  event.stopPropagation();
  history.replaceState(history.state, '', a.hash);
  location.reload();
});
