// Lining up the speakers (left channel) with the piano (right channel). Saved on this phone as `shift` and `level`.
'use strict';
const BEAT = 2400, // ms between beats: well over twice the largest shift, so it is clear which note belongs to which click
  REACH = Number($('lag').max);
const beats = (() => {
  // A piano note and a woodblock click on every beat, for a minute. It starts again by itself.
  const count = 25,
    events = [],
    click = new Int16Array(((count + 1) * BEAT * 44100) / 1000);
  for (let i = 0; i < count; i++) {
    events.push(i ? BEAT - 250 : 1000, 72, 70, 250, 72, 0);
    const first = Math.round((1 + (i * BEAT) / 1000) * 44100);
    for (let k = 0; k < 4400; k++)
      click[first + k] = 19660 * Math.sin((2 * Math.PI * 1100 * k) / 44100) * Math.exp(-k / 700) * Math.min(1, k / 30);
  }
  return {
    id: 'test',
    title: 'Lining up',
    composer: 'Piano and speakers',
    seconds: 61,
    events,
    clicks: [click, click],
  };
})();
let stride = 160, // ms the next answer moves the speakers. Halves each time the answer flips
  heard = 0, // the last answer: 1 speakers first, -1 piano first
  before = null; // the song to go back to
const aligning = () => want && (pending?.song ?? current?.song) === beats;
function showAlign() {
  $('lagvalue').textContent = shift
    ? `${(Math.abs(shift) / 1000).toFixed(2)} s ${shift > 0 ? 'later' : 'earlier'}`
    : 'no change';
  $('lag').value = shift;
  $('level').value = $('bandlevel').value = level;
  $('bandvalue').textContent = `${Math.round(level * 100)}%`;
  paint($('lag'));
  paint($('level'));
  paint($('bandlevel'));
  $('beat').textContent = aligning() ? 'Stop' : 'Start';
  for (const b of $('which').children) b.disabled = !aligning();
}
function again() {
  save('shift', shift);
  save(levelKey(), level);
  const song = pending?.song ?? current?.song;
  if (aligning()) play(beats);
  else if (song?.backing && hear !== 'piano') replay(); // heard in this song too
  else prepare();
  showAlign();
}
function answer(first) {
  if (heard && first !== heard) stride = Math.max(20, stride / 2);
  heard = first;
  const to = Math.max(-REACH, Math.min(REACH, shift + first * stride));
  $('aligned').textContent =
    to === shift
      ? 'That’s as far as it goes. Check that both are connected to the same receiver.'
      : 'Moved. Listen again.';
  shift = to;
  again();
}
function stopBeats() {
  if (aligning()) pause();
  if (pending?.song === beats) pending = null;
  if (current?.song === beats) {
    current = before?.current ?? null;
    paused = before?.ms ?? 0;
    show();
    say(current ? 'Press play to carry on' : 'Nothing playing yet');
  }
  showAlign();
}
$('align').onclick = $('alignsong').onclick = () => {
  $('help').close();
  stride = 160;
  heard = 0;
  $('aligned').textContent = '';
  showAlign();
  $('aligner').showModal();
};
$('beat').onclick = () => {
  if (aligning()) return stopBeats();
  if (current?.song !== beats) before = current?.song.id === 'test' ? null : { current, ms: position() };
  $('aligned').textContent = '';
  play(beats);
  showAlign();
};
$('speakersfirst').onclick = () => answer(1);
$('pianofirst').onclick = () => answer(-1);
$('together').onclick = () => {
  stopBeats();
  $('aligned').textContent = 'Lined up, and saved on this phone.';
};
$('lag').oninput = () => {
  shift = Number($('lag').value);
  showAlign();
};
$('level').oninput = $('bandlevel').oninput = event => {
  level = Number(event.target.value);
  showAlign();
};
$('lag').onchange = $('level').onchange = $('bandlevel').onchange = again;
$('aligndone').onclick = () => $('aligner').close();
$('aligner').addEventListener('close', stopBeats); // also Escape
