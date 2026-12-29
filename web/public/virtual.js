// The Virtual piano: plays a song's notes on a sampled grand piano or Rhodes electric piano, with reverb and the backing track, into a WAV
// for the same audio element that carries the PianoDisc signal. So the queue, the lock screen and playing on with the phone
// locked work the same in both. piano.py makes the samples, this decides which one sounds when, and mixer.js mixes them.
'use strict';
const VirtualPiano = (() => {
  const RATE = 44100,
    MASTER = 0.8, // loud pieces just reach full scale
    ROOM = 300e6; // bytes of decoded samples to keep
  const between = (x, xs, ys) => {
    let i = 1;
    while (i < xs.length - 1 && x > xs[i]) i++;
    const share = Math.max(0, Math.min(1, (x - xs[i - 1]) / (xs[i] - xs[i - 1])));
    return ys[i - 1] + (ys[i] - ys[i - 1]) * share;
  };
  const db = d => 10 ** (d / 20);
  // Seconds for a damper to silence a string.
  const damping = midi => between(midi, [21, 48, 72, 88], [1, 0.6, 0.35, 0.25]);

  // ---- samples
  // Each instrument is a folder: 'piano' or 'rhodes'.
  const lists = new Map(), // instrument to the promise of what is in its folder
    files = new Map(), // 'instrument/name' to the promise of its bytes
    given = new Map(); // 'instrument/name/part' to { size: promise, need } of the samples the mixer has, oldest first
  let mixer,
    number = 0;
  const waiting = new Map(); // number to who is waiting for the mixer's reply
  function ask(action, message = {}, moved = []) {
    if (!mixer) {
      mixer = new Worker('/mixer.js');
      mixer.onmessage = ({ data }) => {
        const { ok, no } = waiting.get(data.number);
        waiting.delete(data.number);
        data.error ? no(Error(data.error)) : ok(data);
      };
      mixer.onerror = () => {
        for (const { no } of waiting.values()) no(Error('The virtual piano could not be loaded.'));
        waiting.clear();
        given.clear();
        mixer = null;
      };
    }
    return new Promise((ok, no) => {
      waiting.set(++number, { ok, no });
      mixer.postMessage({ ...message, action, number }, moved);
    });
  }
  const once = (map, id, make) => {
    if (!map.has(id)) {
      const made = make();
      map.set(id, made);
      made.catch(() => map.delete(id)); // to try again next time
    }
    return map.get(id);
  };
  const samples = kind => once(lists, kind, async () => ({ kind, ...(await packIndex(kind)) }));
  const bytesOf = (kit, name) => once(files, `${kit.kind}/${name}`, () => loadPack(kit.kind, name, kit.files[name]));
  // need: how many seconds of it are heard. The rest is let go, because decoded audio is large.
  function sample(kit, name, part, need) {
    const { parts } = kit.files[name],
      id = `${kit.kind}/${name}/${part}`;
    let found = given.get(id);
    given.delete(id);
    if (!found || found.need < need) {
      const size = bytesOf(kit, name)
        .then(data => {
          const start = parts.slice(0, part).reduce((sum, p) => sum + p.size, 0);
          return decoder.decodeAudioData(data.slice(start, start + parts[part].size));
        })
        .then(async whole => {
          const sides = [0, 1].map(c => whole.getChannelData(c).slice(0, Math.ceil(need * RATE)));
          await ask(
            'sample',
            { id, sides },
            sides.map(x => x.buffer),
          );
          return Math.min(whole.length, Math.ceil(need * RATE)) * 8;
        });
      found = { size, need };
      size.catch(() => given.delete(id));
    }
    given.set(id, found);
    return found.size;
  }
  // Only between songs: one that is being mixed needs all of its samples.
  async function tidy() {
    let total = 0;
    const old = [];
    for (const [id, { size }] of [...given].reverse()) {
      total += await size;
      if (total > ROOM) old.push(id);
    }
    if (jobs.size) return;
    for (const id of old) given.delete(id);
    if (old.length) ask('forget', { ids: old });
  }

  // ---- what sounds when
  // Turns the events into sounds: { at, end, fade, name, part, rate, gain }, in seconds of the finished audio.
  function score({ events, speed = 1, seconds = 0, timbre = 0 }, { files, dampers }) {
    const felt = Math.max(0, -timbre);
    const sounds = [],
      held = new Map(), // key to its sound, while the key is down
      ringing = new Map(); // and after, while the pedal keeps it going
    const names = Object.keys(files).filter(Number).map(Number),
      key = midi => names.reduce((best, n) => (Math.abs(n - midi) < Math.abs(best - midi) ? n : best)),
      damped = midi => midi <= dampers;
    const add = (at, midi, name, part, gain, more) => {
      const { tune, parts } = files[name],
        rate = midi ? 2 ** ((midi - name) / 12 + tune / 1200) : 1;
      const sound = { at, midi, name, part, rate, gain: gain * parts[part].gain, end: Infinity, fade: 0.1, ...more };
      sound.over = at + parts[part].seconds / rate;
      sounds.push(sound);
      return sound;
    };
    const extra = (at, midi, kind, gain) => {
      const name = midi ? key(midi) : 'pedal',
        choices = (files[name]?.parts ?? []).flatMap((p, i) => (p.kind === kind ? [i] : []));
      if (choices.length) add(at, midi, name, choices[sounds.length % choices.length], gain, {});
    };
    const strike = (at, midi, v) => {
      const name = key(midi),
        layers = files[name].parts.filter(p => p.velocity),
        speeds = layers.map(p => p.velocity);
      let part = 0;
      // Felt takes a more gently struck recording and bright a harder one, both played as loud as this note should be.
      // Not the very softest for felt, whose hiss would come up with it.
      const touch = felt ? Math.max(Math.min(v, 40), v * (1 - 0.6 * felt)) : v + 36 * timbre;
      speeds.forEach((s, i) => {
        if (Math.abs(s - touch) < Math.abs(speeds[part] - touch)) part = i;
      });
      // Between two recorded strengths the loudness is in between too, so no step is heard where the layers change.
      let top = -Infinity;
      const levels = layers.map(p => (top = Math.max(top, p.level)));
      const level = between(v, speeds, levels) - layers[part].level + 12 * Math.log10(Math.max(v, 8) / 100);
      const sound = add(at, midi, name, part, db(level), { v, rise: 0.014 * felt });
      held.set(midi, sound);
    };
    const damp = (sound, at, fade = damping(sound.midi)) => {
      sound.end = at;
      sound.fade = fade;
      // The strings around it answer as the damper lands: less, the longer the note has died away.
      const answer = db(-4 - 7 * (at - sound.at)) * (sound.v / 127) ** 2;
      if (fade > 0.15 && answer > 0.01) extra(at, sound.midi, 'ring', answer);
    };
    let ms = 0,
      pedal = false;
    for (let i = 0; i < events.length; i += 3) {
      ms += events[i];
      const at = ms / 1000 / speed,
        midi = events[i + 1],
        value = events[i + 2];
      if (midi === 192) {
        const down = value >= 64;
        if (down !== pedal) extra(at, 0, down ? 'down' : 'up', db(-24 + 6 * felt));
        if (!down) {
          for (const sound of ringing.values()) damp(sound, at);
          ringing.clear();
        }
        pedal = down;
      } else if (value) {
        const before = held.get(midi) ?? ringing.get(midi);
        if (before) damp(before, at, 0.12); // the hammer meets a string that is still moving
        ringing.delete(midi);
        strike(at, midi, value);
      } else if (held.has(midi)) {
        const sound = held.get(midi);
        held.delete(midi);
        extra(at, midi, 'release', db(-37 + 12 * felt) * (0.3 + sound.v / 127));
        if (pedal || !damped(midi)) ringing.set(midi, sound);
        else damp(sound, at);
      }
    }
    const length = Math.max(seconds / speed, ms / 1000 / speed);
    for (const sound of [...held.values(), ...ringing.values()]) damp(sound, length + 0.5, 2);
    const needs = {};
    for (const s of sounds) {
      s.over = Math.min(s.over, s.end + s.fade * 2);
      s.id = `${s.name}/${s.part}`;
      needs[s.id] = Math.max(needs[s.id] ?? 0, (s.over - s.at) * s.rate + 0.1);
    }
    return { sounds: sounds.sort((a, b) => a.at - b.at), needs, length };
  }

  // How much to turn the piano and the backing up or down, to balance them as in the recording, where the piano was `share`
  // of the sound. Together they are as loud as the piano alone. It stays within limits, so neither is ever lost.
  // portion: how much of the whole backing's sound this is, so the voice alone is as loud as it is with the band.
  async function balance(sounds, frames, backing, share = 0.5, portion = 1) {
    const { power } = await ask('power', { sounds, frames }),
      piano = Math.min(0.9, Math.max(0.25, share));
    let sum = 0,
      count = 0;
    for (const x of backing) for (let i = 0; i < x.length; i += 7, count++) sum += (x[i] / 32768) ** 2;
    if (!sum || !power) return { piano: 1, others: 0.5 };
    return {
      piano: Math.sqrt(piano),
      others: Math.min(2, MASTER * Math.sqrt(((1 - piano) * power * count * portion) / sum)),
    };
  }

  // ---- rendering
  const jobs = new Map(); // what is being rendered, by key
  // key: says which song and settings these are. rush: someone is waiting for it, so other work stops until it is done.
  // alive: whether it is still wanted. progress: called with the share that is done.
  function render(song, { key, rush = false, alive = () => true, progress }) {
    let job = jobs.get(key);
    if (!job) {
      job = { rush: false, wanted: [], progress: [] };
      jobs.set(key, job);
      job.done = work(song, job).finally(() => {
        jobs.delete(key);
        tidy().catch(() => {});
      });
    }
    job.rush ||= rush;
    job.wanted.push(alive);
    if (progress) job.progress.push(progress);
    return job.done;
  }
  async function work(song, job) {
    const pause = async () => {
      if (!job.rush)
        for (let other; (other = [...jobs.values()].find(j => j !== job && j.rush));) await other.done.catch(() => {});
      if (!job.wanted.some(alive => alive())) throw Error('No longer wanted.');
    };
    const kit = await samples(song.instrument ?? 'piano');
    const notes = score(song, kit),
      { decay = 2, backing = null, level = 1, loud = 1, timbre = 0, sway = 0, share, portion, mute = false } = song,
      wet = mute ? 0 : (song.wet ?? 0),
      air = backing ? (song.air ?? 0) : 0; // the backing's own reverb
    const total = notes.length + 1.6 + (wet || air ? decay * 0.7 : 0); // the last notes die away, and the end is silent
    const needed = Object.entries(notes.needs);
    let got = 0;
    await Promise.all(
      needed.map(async ([id, need]) => {
        const [name, part] = id.split('/');
        await sample(kit, name, Number(part), need);
        for (const f of job.progress) f((++got / needed.length) * 0.4);
      }),
    );
    const frames = Math.round(total * RATE),
      me = String(++number),
      parts = [];
    const sounds = notes.sounds.map(s => ({ ...s, id: `${kit.kind}/${s.id}` }));
    const gains = backing ? await balance(sounds, frames, backing, share, portion) : { piano: 1, others: 0 },
      volume = level * gains.others,
      master = MASTER * loud * gains.piano;
    try {
      const { step } = await ask('open', {
        job: me,
        sounds: mute ? [] : sounds,
        frames,
        master,
        timbre,
        wet,
        air,
        decay,
        sway,
      });
      for (let first = 0; first < frames; first += step) {
        await pause();
        const { pcm } = await ask('block', {
          job: me,
          volume,
          backing: backing?.map(x => x.slice(first, first + step)),
        });
        parts.push(new Blob([pcm]));
        for (const f of job.progress) f(0.4 + 0.6 * Math.min(1, (first + step) / frames));
      }
    } finally {
      ask('close', { job: me });
    }
    return new Blob(parts);
  }

  // A WAV of rendered audio from `seconds` on. It only points at the samples, so seeking and resuming are instant.
  async function wav(pcm, seconds = 0) {
    const first = Math.min(pcm.size, Math.max(0, Math.round(seconds * RATE)) * 4),
      size = pcm.size - first,
      view = new DataView(new ArrayBuffer(44));
    const text = (o, s) => [...s].forEach((c, i) => view.setUint8(o + i, c.charCodeAt(0)));
    text(0, 'RIFF');
    view.setUint32(4, 36 + size, true);
    text(8, 'WAVEfmt ');
    view.setUint32(16, 16, true);
    view.setUint16(20, 1, true);
    view.setUint16(22, 2, true);
    view.setUint32(24, RATE, true);
    view.setUint32(28, RATE * 4, true);
    view.setUint16(32, 4, true);
    view.setUint16(34, 16, true);
    text(36, 'data');
    view.setUint32(40, size, true);
    const fade = Math.min(size, 882 * 4), // 20 ms, so starting in the middle doesn't click
      start = new Int16Array(await pcm.slice(first, first + fade).arrayBuffer());
    if (first) for (let i = 0; i < start.length; i++) start[i] *= (i >> 1) / 882;
    return new Blob([view, start, pcm.slice(first + fade)], { type: 'audio/wav' });
  }
  const silence = () => wav(new Blob([new Int16Array(RATE * 2 * 4)]));
  return { render, wav, silence, forget: () => (lists.clear(), files.clear()) };
})();
