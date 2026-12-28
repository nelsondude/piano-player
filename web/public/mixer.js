// Mixes the virtual piano's notes, room and backing track into 16-bit audio, in a worker. virtual.js says what to play.
// It is plain arithmetic, so the same song always gives the same audio. Web Audio can't promise that: Safari's sample
// players skip a moment, and play on late, whenever another part of the browser touches them while they render.
'use strict';
const RATE = 44100,
  SWAY = 4.2; // times a second the electric piano's tremolo goes from side to side
const samples = new Map(), // id to its [left, right]
  jobs = new Map();

// ---- the room
// Reflections that thin out over `decay` seconds, the bright ones first, as in a real hall. Both sides, equally strong.
function room(decay) {
  const frames = Math.round((decay + 0.05) * RATE),
    wait = Math.round(0.018 * RATE),
    sides = [new Float32Array(frames), new Float32Array(frames)];
  let seed = 7,
    energy = 0;
  const random = () => (seed = (Math.imul(seed, 1664525) + 1013904223) | 0) / 2 ** 31;
  const early = [
    [
      [11, 3],
      [19, 2.4],
      [31, -1.9],
      [47, 1.3],
    ], // ms and strength
    [
      [13, 3],
      [23, -2.2],
      [37, 1.8],
      [53, 1.2],
    ],
  ];
  sides.forEach((x, side) => {
    let low = 0,
      rumble = 0;
    for (let i = wait; i < frames; i++) {
      const t = (i - wait) / RATE,
        share = t / decay;
      low += (0.62 * Math.exp(-2.6 * share) + 0.05) * (random() - low);
      rumble += 0.02 * (low - rumble);
      x[i] = (low - rumble) * Math.exp(-6.9 * share) * Math.min(1, 0.25 + t / 0.03);
    }
    for (const [ms, size] of early[side]) x[Math.round(ms * 44.1)] += size;
    for (const v of x) energy += v * v;
  });
  const scale = Math.sqrt(2 / energy);
  for (const x of sides) for (let i = 0; i < frames; i++) x[i] *= scale;
  return sides;
}

// ---- fast convolution
let turns = null; // cosines and sines for the largest size so far
function fft(re, im) {
  const n = re.length;
  if (turns?.n !== n) {
    turns = { n, cos: new Float32Array(n / 2), sin: new Float32Array(n / 2) };
    for (let i = 0; i < n / 2; i++) {
      turns.cos[i] = Math.cos((2 * Math.PI * i) / n);
      turns.sin[i] = -Math.sin((2 * Math.PI * i) / n);
    }
  }
  const { cos, sin } = turns;
  for (let i = 1, j = 0; i < n; i++) {
    let bit = n >> 1;
    for (; j & bit; bit >>= 1) j ^= bit;
    j ^= bit;
    if (i < j) {
      let t = re[i];
      re[i] = re[j];
      re[j] = t;
      t = im[i];
      im[i] = im[j];
      im[j] = t;
    }
  }
  for (let half = 1; half < n; half *= 2) {
    const step = n / (2 * half);
    for (let start = 0; start < n; start += 2 * half)
      for (let i = start, k = 0; i < start + half; i++, k += step) {
        const j = i + half,
          a = re[j] * cos[k] - im[j] * sin[k],
          b = re[j] * sin[k] + im[j] * cos[k];
        re[j] = re[i] - a;
        im[j] = im[i] - b;
        re[i] += a;
        im[i] += b;
      }
  }
}
// The room's answer to a block, in one go for both sides: left is the real part and right the imaginary part.
let hall = null; // { decay, size, step, and the room's own spectrum }
function halls(decay) {
  if (hall?.decay !== decay) {
    const [left, right] = room(decay);
    let size = 2 ** 17;
    while (size < left.length * 2.4) size *= 2;
    const re = new Float32Array(size),
      im = new Float32Array(size);
    re.set(left);
    im.set(right);
    fft(re, im);
    hall = { decay, size, step: size - left.length, re, im };
  }
  return hall;
}
function echo([left, right], decay) {
  const { size: n, re: hr, im: hi } = halls(decay),
    re = new Float32Array(n),
    im = new Float32Array(n);
  re.set(left);
  im.set(right);
  fft(re, im);
  for (let i = 0; i <= n / 2; i++) {
    const j = (n - i) & (n - 1);
    // Take left and right apart, in the sound and in the room, multiply, and put them together again.
    const lr = (re[i] + re[j]) / 2,
      li = (im[i] - im[j]) / 2,
      rr = (im[i] + im[j]) / 2,
      ri = (re[j] - re[i]) / 2;
    const Lr = (hr[i] + hr[j]) / 2,
      Li = (hi[i] - hi[j]) / 2,
      Rr = (hi[i] + hi[j]) / 2,
      Ri = (hr[j] - hr[i]) / 2;
    const ar = lr * Lr - li * Li,
      ai = lr * Li + li * Lr,
      br = rr * Rr - ri * Ri,
      bi = rr * Ri + ri * Rr;
    // Swapped, so that the same transform goes back.
    re[i] = ai + br;
    im[i] = ar - bi;
    re[j] = br - ai;
    im[j] = ar + bi;
  }
  fft(re, im);
  for (let i = 0; i < n; i++) {
    const t = re[i];
    re[i] = im[i] / n;
    im[i] = t / n;
  }
  return [re, im];
}

// ---- notes
// Adds one sound to a block that starts at frame `first`. Between samples it follows a curve through the four nearest.
function play(sound, [outL, outR], first) {
  const [left, right] = samples.get(sound.id),
    { rate } = sound,
    begin = sound.at * RATE,
    end = sound.end * RATE,
    fade = 1 / ((Math.log(sound.fade + 1) / Math.log(200)) * RATE),
    rise = sound.rise ? 1 / ((sound.rise / 5) * RATE) : 0,
    last = Math.min(outL.length, Math.ceil(sound.over * RATE) - first);
  let i = Math.max(0, Math.ceil(begin) - first);
  const slower = Math.exp(-fade),
    nearer = Math.exp(-rise);
  let fading = first + i > end ? Math.exp((end - first - i) * fade) : 1,
    missing = rise ? Math.exp((begin - first - i) * rise) : 0;
  let place = (first + i - begin) * rate;
  const limit = left.length - 3;
  for (; i < last; i++, place += rate) {
    const p = Math.floor(place);
    if (p >= limit) break;
    const x = place - p,
      a = p ? p - 1 : 0;
    if (first + i > end) fading *= slower;
    const g = sound.gain * fading * (1 - missing);
    if (missing) missing = missing < 1e-5 ? 0 : missing * nearer;
    const w0 = x * (-0.5 + x * (1 - 0.5 * x)),
      w1 = 1 + x * x * (1.5 * x - 2.5),
      w2 = x * (0.5 + x * (2 - 1.5 * x)),
      w3 = x * x * (0.5 * x - 0.5);
    outL[i] += g * (left[a] * w0 + left[p] * w1 + left[p + 1] * w2 + left[p + 2] * w3);
    outR[i] += g * (right[a] * w0 + right[p] * w1 + right[p + 1] * w2 + right[p + 2] * w3);
  }
}
// A shelf that lifts or lowers everything above `frequency` by `gain` dB (Audio EQ Cookbook, R. Bristow-Johnson).
function shelf(frequency, gain) {
  const A = 10 ** (gain / 40),
    w = (2 * Math.PI * frequency) / RATE,
    c = Math.cos(w),
    s = Math.sin(w) * Math.SQRT2 * Math.sqrt(A),
    a0 = A + 1 - (A - 1) * c + s;
  const b0 = (A * (A + 1 + (A - 1) * c + s)) / a0,
    b1 = (-2 * A * (A - 1 + (A + 1) * c)) / a0,
    b2 = (A * (A + 1 + (A - 1) * c - s)) / a0,
    a1 = (2 * (A - 1 - (A + 1) * c)) / a0,
    a2 = (A + 1 - (A - 1) * c - s) / a0;
  const memory = [
    [0, 0],
    [0, 0],
  ];
  return sides =>
    sides.forEach((x, side) => {
      let [m1, m2] = memory[side];
      for (let i = 0; i < x.length; i++) {
        const v = x[i],
          y = b0 * v + m1;
        m1 = b1 * v - a1 * y + m2;
        m2 = b2 * v - a2 * y;
        x[i] = y;
      }
      memory[side] = [m1, m2];
    });
}
const curb = x => (Math.abs(x) < 0.7 ? x : Math.sign(x) * (0.7 + 0.29 * Math.tanh((Math.abs(x) - 0.7) / 0.29)));

// ---- a song, block by block
// wet and air: how much reverb the notes and the backing get.
function open({ job, sounds, frames, master, timbre, wet, air = 0, decay, sway }) {
  const step = wet || air ? halls(decay).step : 4 * RATE,
    tone = timbre && (timbre < 0 ? shelf(1100, 20 * timbre) : shelf(2200, 8 * timbre));
  jobs.set(job, {
    sounds,
    frames,
    master,
    tone,
    wet,
    air,
    decay,
    sway,
    first: 0,
    step,
    playing: [],
    next: 0,
    rest: null,
  });
  return { step };
}
// The average power of the notes, from a few seconds here and there: enough to set a balance by.
function power({ sounds, frames }) {
  const parts = 16,
    size = 2 * RATE;
  let sum = 0;
  for (let k = 0; k < parts; k++) {
    const first = Math.max(0, Math.round(((k + 0.5) / parts) * frames - size / 2)),
      sides = [new Float32Array(size), new Float32Array(size)];
    for (const s of sounds) if (s.at * RATE < first + size && s.over * RATE > first) play(s, sides, first);
    for (const x of sides) for (const v of x) sum += v * v;
  }
  return { power: sum / (parts * size * 2) };
}
// backing: 16-bit [left, right] of this block.
function block({ job, backing, volume }) {
  const song = jobs.get(job),
    { sounds, frames, first, wet, air, sway } = song,
    size = Math.min(song.step, frames - first),
    dry = [new Float32Array(size), new Float32Array(size)];
  while (song.next < sounds.length && sounds[song.next].at * RATE < first + size)
    song.playing.push(sounds[song.next++]);
  for (const sound of song.playing) play(sound, dry, first);
  song.playing = song.playing.filter(s => s.over * RATE > first + size);
  if (song.tone) song.tone(dry);
  for (let i = 0; i < size; i++) {
    const side = sway ? 0.6 * sway * Math.sin((2 * Math.PI * SWAY * (first + i)) / RATE) : 0;
    dry[0][i] *= song.master * (1 + side);
    dry[1][i] *= song.master * (1 - side);
  }
  const other = [0, 1].map(c => backing && Float32Array.from(backing[c], x => (x / 32768) * volume));
  let answer = null;
  if (wet || air) {
    const sent = dry.map((x, c) => x.map((v, i) => v * wet + (other[c]?.[i] ?? 0) * air));
    answer = echo(sent, song.decay);
    song.rest?.forEach((before, c) => {
      for (let i = 0; i < before.length; i++) answer[c][i] += before[i];
    });
    song.rest = answer.map(x => x.slice(size, size + halls(song.decay).size - song.step));
  }
  const pcm = new Int16Array(size * 2);
  for (const c of [0, 1])
    for (let i = 0; i < size; i++) {
      const x = dry[c][i] + (answer ? answer[c][i] : 0) + (other[c]?.[i] ?? 0);
      pcm[2 * i + c] = curb(x * Math.min(1, (frames - first - i) / (RATE * 0.8))) * 32767; // ends in silence
    }
  song.first += size;
  return { pcm: pcm.buffer };
}
const actions = {
  open,
  power,
  block,
  close: ({ job }) => void jobs.delete(job),
  sample: ({ id, sides }) => void samples.set(id, sides),
  forget: ({ ids }) => ids.forEach(id => samples.delete(id)),
};
onmessage = ({ data }) => {
  try {
    const reply = actions[data.action](data) ?? {};
    postMessage({ ...reply, number: data.number }, reply.pcm ? [reply.pcm] : []);
  } catch (error) {
    postMessage({ number: data.number, error: String(error) });
  }
};
