// Home, artists, and the songs of a collection.
'use strict';
// The address after # says what is on screen: nothing for home, 'artists', or a collection. Looking around
// never changes what is playing. Only a play button or a song does.
let view = '',
  mood = '',
  sort = '',
  spotify = {}, // playlist name to its Spotify id
  picks = {}; // hand-picked playlists: name to { about, songs: { id: note } }
const make = (tag, props, ...inside) => {
  const e = Object.assign(document.createElement(tag), props);
  e.append(...inside);
  return e;
};
const songCount = n => `${n} ${n === 1 ? 'song' : 'songs'}`,
  icon = d => {
    const i = document.createElement('template');
    i.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${d}"/></svg>`;
    return i.content;
  };
function tally(of) {
  const sizes = new Map();
  for (const s of songs) if (!s.aria) for (const key of of(s)) sizes.set(key, (sizes.get(key) ?? 0) + 1);
  return [...sizes];
}
const artists = () => tally(s => [s.composer]),
  genres = () =>
    tally(s => [s.genre]).sort(
      (a, b) => (b[0] === 'holiday' && inSeason) - (a[0] === 'holiday' && inSeason) || b[1] - a[1],
    );
const playlists = () =>
  tally(s => Object.keys(s.lists ?? {})).sort((a, b) => by(nameOf('list:' + a[0]), nameOf('list:' + b[0])));
function begin(from) {
  source = from;
  save('source', source);
  fill();
  step(1);
}
function row(id, size, main, about = '') {
  // opens on the left, plays on the right
  const name = nameOf(id),
    open = make(
      'button',
      { className: 'open' },
      make('b', { textContent: name }),
      make('small', { textContent: size ? songCount(size) + (about && ` · ${about}`) : 'Tap a heart to add one' }),
    );
  const start = make('button', { className: main ? 'go' : 'go quiet', disabled: !size }, icon('M8 4.5v15l12-7.5z'));
  start.setAttribute('aria-label', `Play ${name}`);
  open.onclick = () => go(id);
  start.onclick = () => begin({ id });
  return make('li', { className: 'row' }, open, start);
}
function link(id, size) {
  const b = make(
    'button',
    { className: 'open' },
    make('b', { textContent: id === 'artists' ? 'Artists' : nameOf(id) }),
    make('small', { textContent: id === 'artists' ? `${size} artists` : songCount(size) }),
    icon('M8.5 5 7 6.5 12.500 12 7 17.500 8.500 19l7-7z'),
  );
  b.onclick = () => go(id);
  return make('li', { className: 'row' }, b);
}
function section(title, ...inside) {
  return make('section', {}, make('h3', { textContent: title }), ...inside);
}
function home() {
  const tile = (id, size) => {
    const b = make(
      'button',
      {},
      make('b', { textContent: nameOf(id) }),
      ...(size ? [make('small', { textContent: size })] : []),
    );
    b.onclick = () => go(id);
    return b;
  };
  const lists = playlists().filter(([name]) => !picks[name]);
  $('home').replaceChildren(
    ...(Object.keys(picks).length
      ? [
          section(
            'Start here',
            make(
              'ul',
              {},
              ...Object.entries(picks).map(([name, { about }]) =>
                row('list:' + name, songsIn({ id: 'list:' + name }).length, false, about),
              ),
            ),
          ),
        ]
      : []),
    make(
      'ul',
      {},
      row('all', songsIn({ id: 'all' }).length, true),
      ...(songsIn({ id: 'aria' }).length ? [row('aria', songsIn({ id: 'aria' }).length, false, 'written by AI')] : []),
      row('loved', songsIn({ id: 'loved' }).length),
      ...(wanted.size ? [row('downloaded', songsIn({ id: 'downloaded' }).length)] : []),
      link('artists', artists().length),
      row('captured', songsIn({ id: 'captured' }).length),
      row('backed', songsIn({ id: 'backed' }).length),
    ),
    ...(lists.length
      ? [section('Playlists', make('ul', {}, ...lists.map(([name, size]) => row('list:' + name, size))))]
      : []),
    section('Moods', make('div', { className: 'split' }, ...['calm', 'flowing', 'lively'].map(m => tile('mood:' + m)))),
    section('Genres', make('div', { className: 'tiles' }, ...genres().map(([g, size]) => tile('genre:' + g, size)))),
  );
}
function list() {
  const words = plain($('search').value).split(/\s+/).filter(Boolean),
    has = text => words.every(w => text.includes(w));
  const collection = view && view !== 'artists',
    all = collection ? songsIn({ id: view }) : songs,
    searching = words.length > 0;
  const found = collection
    ? songsIn({ id: view, mood, sort }).filter(s => has(s.key))
    : !view && searching
      ? songs.filter(s => has(s.key))
      : [];
  const [kind, name] = split(view);
  let rows = [];
  if (view === 'artists')
    rows = artists()
      .filter(([name]) => has(plain(name)))
      .sort((a, b) => (sort === 'title' ? by(a[0], b[0]) : b[1] - a[1] || by(a[0], b[0])))
      .map(([name, size]) => link('artist:' + name, size));
  else if (!view && searching)
    rows = [
      ...playlists().map(([n, size]) => ['list:' + n, size]),
      ...genres().map(([n, size]) => ['genre:' + n, size]),
      ...artists()
        .sort((a, b) => b[1] - a[1])
        .map(([n, size]) => ['artist:' + n, size]),
    ]
      .filter(([id]) => has(plain(nameOf(id))))
      .slice(0, 4)
      .map(([id, size]) => row(id, size));
  $('home').hidden = !!view || searching;
  $('count').textContent =
    view === 'artists' ? `${rows.length} ${rows.length === 1 ? 'artist' : 'artists'}` : songCount(found.length);
  $('start').disabled = !found.length;
  for (const b of $('moods').children) {
    b.setAttribute('aria-pressed', b.value === mood);
    b.disabled = !!b.value && !all.some(s => s.mood === b.value);
  }
  const empty =
    !$('home').hidden || found.length || rows.length
      ? ''
      : view === 'loved' && !all.length
        ? 'No favorites yet. Tap a heart next to a song to add it.'
        : mood
          ? 'Nothing matches. Try another mood.'
          : 'Nothing matches. Check the spelling or try fewer words.';
  $('note').textContent = empty;
  $('note').hidden = !empty;
  $('rows').replaceChildren(...rows);
  $('list').replaceChildren(
    ...found.map(song => {
      const li = document.createElement('li'),
        go = document.createElement('button'),
        add = document.createElement('button'),
        like = document.createElement('button');
      li.dataset.id = song.id;
      li.setAttribute('aria-current', song === current?.song);
      go.className = 'song';
      for (const [tag, text] of [
        ['b', song.title],
        ['small', ''],
      ])
        go.append(make(tag, { textContent: text }));
      go.children[1].append(
        make('time', { textContent: clock(song.seconds) }),
        make('span', { textContent: song.composer }),
      );
      if (song.backing) go.children[1].append(make('i', { textContent: song.part ?? 'Backing' }));
      go.onclick = () => {
        if (song === current?.song) return want ? openPlayer() : toggle();
        turn++;
        source = { id: view || 'all', mood, sort };
        save('source', source);
        fill(song);
        play(song);
      };
      const remark = kind === 'list' && picks[name]?.songs[song.id];
      if (remark) go.append(make('p', { textContent: remark }));
      add.className = 'queue';
      add.setAttribute('aria-label', `Queue ${song.title}`);
      queued(add, song.id);
      add.onclick = () => enqueue(song);
      like.className = 'heart';
      like.setAttribute('aria-label', `Favorite ${song.title}`);
      heart(like, song.id);
      like.onclick = () => love(song.id);
      const hold = make('button', { className: 'keep', hidden: song.aria || !globalThis.caches });
      hold.onclick = () => (wanted.has(song.id) ? remove([song]) : download([song]));
      li.append(go, hold, add, like);
      saving(li);
      return li;
    }),
  );
}
// Draws the screen the address asks for.
function route() {
  let id = '';
  try {
    id = decodeURIComponent(location.hash.slice(1));
  } catch {}
  view = id === 'artists' || (id && songsIn({ id }).length) || id === 'loved' || id === 'downloaded' ? id : '';
  mood = sort = '';
  const [kind] = split(view),
    ways =
      view === 'artists'
        ? [
            ['', 'Most songs'],
            ['title', 'A to Z'],
          ]
        : [
            ...(kind === 'list'
              ? [
                  ['', 'Playlist order'],
                  ['title', 'Title'],
                ]
              : [['', 'Title']]),
            ...(kind === 'artist' ? [] : [['artist', 'Artist']]),
            ['short', 'Shortest'],
            ['long', 'Longest'],
          ];
  $('brand').hidden = !!view;
  $('head').hidden = $('sort').hidden = !view;
  $('start').hidden = view === 'artists';
  $('moods').hidden = !view || view === 'artists' || kind === 'mood';
  $('sort').replaceChildren(...ways.map(([value, text]) => make('option', { value, textContent: text })));
  $('sort').value = '';
  $('search').value = history.state?.words ?? '';
  $('search').placeholder = !view ? 'Search songs and artists' : view === 'artists' ? 'Search artists' : 'Search here';
  $('search').setAttribute('aria-label', $('search').placeholder);
  $('name').textContent = view === 'artists' ? 'Artists' : view ? nameOf(view) : '';
  $('start').setAttribute('aria-label', `Play ${$('name').textContent}`);
  document.title = view ? `${$('name').textContent} · Piano radio` : 'Piano radio';
  const onSpotify = kind === 'list' && spotify[split(view)[1]];
  $('listlink').hidden = !onSpotify;
  $('listlink').href = `https://open.spotify.com/playlist/${onSpotify}`;
  if (!view) home();
  list();
  showDownloads();
}
const depth = () => history.state?.depth ?? 0;
function go(id) {
  history.replaceState({ ...history.state, words: $('search').value, y: scrollY }, '');
  history.pushState({ depth: depth() + 1 }, '', '#' + encodeURIComponent(id));
  route();
  scrollTo(0, 0);
  $('name').focus({ preventScroll: true });
}
