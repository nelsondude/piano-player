// What is known of a song's recording, opened in steps: the basics first, then how its notes and backing were made.
'use strict';
let facts; // songs/about.json, fetched when the first song's details are opened
const factsOf = async song => {
  facts ??= fetch('/songs/about.json').then(reply => {
    if (!reply.ok) throw Error('The details could not be loaded.');
    return reply.json();
  });
  try {
    return (await facts)[song.id] ?? {};
  } catch (error) {
    facts = undefined; // ask again next time
    throw error;
  }
};
// A list of names and values, without the ones that are not known.
const listed = pairs =>
  make(
    'dl',
    {},
    ...pairs
      .filter(([, value]) => value)
      .map(([name, value]) => make('div', {}, make('dt', {}, name), make('dd', {}, value))),
  );
// Filled when it is opened for the first time.
function fold(title, fill) {
  const box = make('details', {}, make('summary', { textContent: title }));
  box.addEventListener('toggle', async () => {
    if (!box.open || box.childElementCount > 1) return;
    const inside = make('div', { textContent: 'Loading…' });
    box.append(inside);
    try {
      inside.replaceChildren(...(await fill()));
    } catch {
      inside.textContent = 'The details couldn’t be loaded. Close this and try again when you’re online.';
      box.addEventListener('toggle', () => inside.remove(), { once: true });
    }
  });
  return box;
}
const MODELS = { becruily_deux: 'Becruily Deux (voice and piano)', 'BS-Rofo-SW-Fixed': 'BS-Roformer SW (six stems)' };
function separation({ separated, separator }) {
  if (!separated) return '';
  const models = separated.split(' then ').map(step => {
    const model = step.split('.ckpt')[0],
      overlap = step.match(/overlap (\d+)/)?.[1];
    return (MODELS[model] ?? model) + (overlap ? `, overlap ${overlap}` : '');
  });
  return [models.join(', then '), separator].filter(Boolean).join(', ');
}
const day = date => new Date(date).toLocaleDateString('en-US', { dateStyle: 'medium', timeZone: 'UTC' });
function making({ method, notes, backing }) {
  const heard = { recording: 'the whole recording', 'piano stem': 'the piano, separated from the rest' };
  const parts = [];
  if (notes)
    parts.push(
      make('h4', { textContent: 'Notes' }),
      listed([
        ['Written down by', notes.model],
        ['Heard from', heard[notes.heard] ?? 'Not recorded'],
        ['Separated by', separation(notes)],
        ['Date', day(notes.at)],
      ]),
    );
  else parts.push(make('p', { textContent: method }));
  if (backing)
    parts.push(
      make('h4', { textContent: 'Backing track' }),
      listed([
        ['Separated by', separation(backing)],
        ['Saved at', backing.level],
        ['Date', day(backing.at)],
      ]),
    );
  if (notes?.filled || backing?.filled)
    parts.push(make('p', { textContent: 'Filled in later, from logs and file dates.' }));
  return parts;
}
function about(song) {
  return fold('About this recording', async () => {
    const its = await factsOf(song),
      piano = Math.round(song.share * 100),
      video = song.youtube && `https://www.youtube.com/watch?v=${song.youtube}`;
    return [
      listed([
        ['Artist', song.composer],
        ['Performer', song.performer],
        ['Album', its.album],
        ['Length', clock(song.seconds)],
        ['Notes played', its.count?.toLocaleString('en-US')],
        [
          'Sound',
          song.backing &&
            piano &&
            `${piano}% piano, ${100 - piano}% ${song.part?.toLowerCase() ?? 'other instruments'}`,
        ],
        ['Added', new Date(song.added * 1000).toLocaleDateString('en-US', { dateStyle: 'medium' })],
        ['Source', video && make('a', { href: video, target: '_blank', rel: 'noopener', textContent: 'YouTube' })],
      ]),
      fold('How it was made', async () => making(its)),
    ];
  });
}
// The player keeps the same details until another song is on.
function showAbout(song) {
  const box = $('about');
  if (box.dataset.id === (song?.id ?? '')) return;
  box.dataset.id = song?.id ?? '';
  box.replaceChildren(...(song ? [about(song)] : []));
}
