// Home, artists, and the songs of a collection.
'use strict';
// links.js reads and writes the address of what is on screen: nothing for home, 'artists', 'performers', or a collection. A song
// is a collection of one. Looking around never changes what is playing. Only a play button or a song does.
let view = '',
  mood = '',
  sort = '',
  missing = '', // why home is showing instead of what the address asks for
  onScreen = '', // the address that was drawn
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
  for (const s of offered()) for (const key of of(s)) sizes.set(key, (sizes.get(key) ?? 0) + 1);
  return [...sizes];
}
const artists = () => tally(namesIn.artist),
  performers = () => tally(namesIn.performer),
  genres = () =>
    tally(s => [s.genre]).sort(
      (a, b) => (b[0] === 'holiday' && inSeason) - (a[0] === 'holiday' && inSeason) || b[1] - a[1],
    );
const tags = () => tally(namesIn.with).sort((a, b) => (a[0] === 'Backing') - (b[0] === 'Backing') || b[1] - a[1]);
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
      'a',
      { className: 'open', href: linkTo({ id }) },
      make('b', { textContent: name }),
      make('small', { textContent: size ? songCount(size) + (about && ` · ${about}`) : 'Tap a heart to add one' }),
    );
  const start = make('button', { className: main ? 'go' : 'go quiet', disabled: !size }, icon('M8 4.5v15l12-7.5z'));
  start.setAttribute('aria-label', `Play ${name}`);
  start.onclick = () => begin({ id });
  return make('li', { className: 'row' }, open, start);
}
const labelOf = id =>
  ({ artist: 'Artist', performer: 'Performer', list: 'Playlist', genre: 'Genre', with: 'Piano with' })[split(id)[0]];
const folk = { artists: 'Artists', performers: 'Performers' }; // the views that list people
function link(id, size) {
  const a = make(
    'a',
    { className: 'open', href: linkTo({ id }) },
    make('b', { textContent: folk[id] ?? nameOf(id) }),
    make('small', { textContent: folk[id] ? `${size} ${id}` : songCount(size) }),
    icon('M8.5 5 7 6.5 12.500 12 7 17.500 8.500 19l7-7z'),
  );
  return make('li', { className: 'row' }, a);
}
function section(title, ...inside) {
  return make('section', {}, make('h3', { textContent: title }), ...inside);
}
function home() {
  const tile = (id, size) =>
    make(
      'a',
      { href: linkTo({ id }) },
      make('b', { textContent: nameOf(id) }),
      ...(size ? [make('small', { textContent: size })] : []),
    );
  const lists = playlists().filter(([name]) => !picks[name]);
  $('home').replaceChildren(
    ...(Object.keys(picks).length
      ? [
          section(
            'Start here',
            make(
              'ul',
              {},
              ...Object.entries(picks)
                .map(([name, { about }]) => [name, songsIn({ id: 'list:' + name }).length, about])
                .filter(([, size]) => size)
                .map(([name, size, about]) => row('list:' + name, size, false, about)),
            ),
          ),
        ]
      : []),
    make(
      'ul',
      {},
      row('all', offered().length, true),
      row('loved', songsIn({ id: 'loved' }).length),
      ...(wanted.size ? [row('downloaded', songsIn({ id: 'downloaded' }).length)] : []),
      link('artists', artists().length),
      link('performers', performers().length),
      row('captured', songsIn({ id: 'captured' }).length),
      row('backed', songsIn({ id: 'backed' }).length),
      ...(songs.some(kinds.pasted) ? [row('pasted', songsIn({ id: 'pasted' }).length)] : []),
    ),
    ...(tags().length
      ? [
          section(
            'Piano with',
            make('div', { className: 'tiles' }, ...tags().map(([name, size]) => tile('with:' + name, size))),
          ),
        ]
      : []),
    ...(lists.length
      ? [section('Playlists', make('ul', {}, ...lists.map(([name, size]) => row('list:' + name, size))))]
      : []),
    section('Moods', make('div', { className: 'split' }, ...['calm', 'flowing', 'lively'].map(m => tile('mood:' + m)))),
    section('Genres', make('div', { className: 'tiles' }, ...genres().map(([g, size]) => tile('genre:' + g, size)))),
  );
}
// What else there is around a song: its artist, playlists and genre.
function around(song) {
  const rows = [
    ...each(song.composer).map(n => 'artist:' + n),
    ...each(guest(song))
      .filter(n => !each(song.composer).includes(n))
      .map(n => 'performer:' + n),
    ...Object.keys(song.lists ?? {}).map(n => 'list:' + n),
    ...namesIn.with(song).map(n => 'with:' + n),
    'genre:' + song.genre,
  ]
    .map(id => [id, songsIn({ id }).length])
    .filter(([, size]) => size > 1)
    .map(([id, size]) => row(id, size, false, labelOf(id)));
  return rows.length ? [section('More like this', make('ul', {}, ...rows))] : [];
}
function choose(song) {
  if (song === current?.song) return want ? openPlayer() : toggle();
  turn++;
  // One song opened by itself carries on with its genre.
  source = view.startsWith('song:') ? { id: 'genre:' + song.genre } : { id: view || 'all', mood, sort };
  save('source', source);
  fill(song);
  play(song);
}
function list() {
  const words = plain($('search').value).split(/\s+/).filter(Boolean),
    has = text => words.every(w => text.includes(w));
  const collection = view && !folk[view],
    all = collection ? songsIn({ id: view }) : offered(),
    searching = words.length > 0;
  const found = collection
    ? songsIn({ id: view, mood, sort }).filter(s => has(s.key))
    : !view && searching
      ? offered().filter(s => has(s.key))
      : [];
  const [kind, name] = split(view);
  const known = new Set(artists().map(([n]) => n)); // found as artists, so not again as performers
  let rows = [];
  if (folk[view])
    rows = (view === 'artists' ? artists() : performers())
      .filter(([name]) => has(plain(name)))
      .sort((a, b) => (sort === 'title' ? by(a[0], b[0]) : b[1] - a[1] || by(a[0], b[0])))
      .map(([name, size]) => link(view.slice(0, -1) + ':' + name, size));
  else if (!view && searching)
    rows = [
      ...playlists().map(([n, size]) => ['list:' + n, size]),
      ...genres().map(([n, size]) => ['genre:' + n, size]),
      ...tags().map(([n, size]) => ['with:' + n, size]),
      ...artists()
        .sort((a, b) => b[1] - a[1])
        .map(([n, size]) => ['artist:' + n, size]),
      ...performers()
        .filter(([n]) => !known.has(n))
        .sort((a, b) => b[1] - a[1])
        .map(([n, size]) => ['performer:' + n, size]),
    ]
      .filter(([id]) => has(plain(nameOf(id))))
      .slice(0, 4)
      .map(([id, size]) => row(id, size, false, labelOf(id)));
  $('home').hidden = !!view || searching;
  $('count').textContent = folk[view]
    ? `${rows.length} ${rows.length === 1 ? view.slice(0, -1) : view}`
    : kind === 'song'
      ? credit(found[0])
      : songCount(found.length);
  $('more').replaceChildren(...(kind === 'song' ? [about(found[0]), ...around(found[0])] : []));
  $('start').disabled = !found.length;
  for (const b of $('moods').children) {
    b.setAttribute('aria-pressed', b.value === mood);
    b.disabled = !!b.value && !all.some(s => s.mood === b.value);
  }
  const empty =
    !$('home').hidden || found.length || rows.length
      ? missing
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
        make('span', { textContent: credit(song) }),
      );
      if (song.backing) go.children[1].append(make('i', { textContent: tag(song) }));
      go.onclick = () => choose(song);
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
      const hold = make('button', { className: 'keep', hidden: !globalThis.caches });
      hold.onclick = () => (wanted.has(song.id) ? remove([song]) : download([song]));
      li.append(go, hold, add, like);
      saving(li);
      return li;
    }),
  );
}
// Draws the screen the address asks for.
function route() {
  if (!songs.length) return; // still loading
  onScreen = asked();
  const link = readLink(onScreen),
    id = findId(link.id, songs),
    some = ['', 'artists', 'performers', 'loved', 'downloaded'].includes(id) || (id && songsIn({ id }).length);
  view = some ? id : '';
  missing = some
    ? ''
    : id && people
      ? 'That link leads to music Piano Player generated. Turn off Only real pianists to see it.'
      : 'That link leads to something that isn’t here any more.';
  const [kind] = split(view),
    ways = folk[view]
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
            : kind === 'pasted'
              ? [
                  ['', 'Newest added'],
                  ['title', 'Title'],
                ]
              : [['', 'Title']]),
          ...(kind === 'artist' ? [] : [['artist', 'Artist']]),
          ['short', 'Shortest'],
          ['long', 'Longest'],
          ...(kind === 'pasted' ? [] : [['new', 'Newest added']]),
          ['old', 'Oldest added'],
        ];
  $('brand').hidden = $('peoplerow').hidden = $('add').hidden = $('account').hidden = !!view;
  $('head').hidden = $('sort').hidden = !view;
  $('find').hidden = kind === 'song';
  $('start').hidden = !!folk[view];
  $('moods').hidden = !view || !!folk[view] || kind === 'mood' || kind === 'song';
  mood = !$('moods').hidden && [...$('moods').children].some(b => b.value === link.mood) ? link.mood : '';
  sort = view && ways.some(([value]) => value === link.sort) ? link.sort : '';
  $('sort').replaceChildren(...ways.map(([value, text]) => make('option', { value, textContent: text })));
  $('sort').value = sort;
  $('search').value = some && kind !== 'song' ? link.words : '';
  $('search').placeholder = !view ? 'Search songs and artists' : folk[view] ? `Search ${view}` : 'Search here';
  $('search').setAttribute('aria-label', $('search').placeholder);
  $('name').textContent = folk[view] ?? (view ? nameOf(view) : '');
  $('start').setAttribute('aria-label', `Play ${$('name').textContent}`);
  showPageTitle();
  const onSpotify = kind === 'list' && spotify[split(view)[1]];
  $('listlink').hidden = !onSpotify;
  $('listlink').href = `https://open.spotify.com/playlist/${onSpotify}`;
  if (!view) home();
  list();
  showDownloads();
}

// ---- the address
// Every entry in the history knows how many of ours came before it (`depth`) and how far down it was (`y`). The open
// player has the address of its song, and remembers the address of the songs it covers (`behind`).
const depth = () => history.state?.depth ?? 0,
  asked = () => (history.state?.player ? history.state.behind : location.hash);
const playerOpen = () => document.body.classList.contains('player');
function rewrite(state, address = location.hash) {
  try {
    history.replaceState(state, '', address || location.pathname);
  } catch {} // Safari refuses after 100 in a few seconds
}
const keepPlace = () => rewrite({ ...history.state, y: scrollY });
// Searching, filtering and ordering change the address in place, so Back leaves the view.
function refine() {
  if (!songs.length) return;
  missing = '';
  rewrite({ depth: depth() }, linkTo({ id: view, words: $('search').value, mood, sort }));
  onScreen = location.hash;
  list();
}
function visit(address) {
  if (address !== asked()) {
    keepPlace();
    history.pushState({ depth: depth() + 1 }, '', address || location.pathname);
  } else if (playerOpen()) return history.back(); // it is right behind the player
  reveal(false);
  route();
  scrollTo(0, 0);
  $('name').focus({ preventScroll: true });
}
const go = id => visit(linkTo({ id }));
// Links are real ones, so they can be copied and opened in a new tab. A plain click stays on this page.
document.addEventListener('click', event => {
  const a = event.target.closest('a[href^="#"]');
  if (!a || event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
  event.preventDefault();
  visit(a.hash);
});
// While the player is open the address is the song that is on.
function follow() {
  const song = current?.song;
  if (playerOpen() && history.state?.player && song && song.id !== 'test')
    rewrite(history.state, linkTo({ id: 'song:' + song.id }));
  showPageTitle();
}
function showPageTitle() {
  const name = (playerOpen() && current?.song.title) || $('name').textContent;
  document.title = name ? `${name} · Piano radio` : 'Piano radio';
}
