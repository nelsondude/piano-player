// Port of piano_player/pianodisc.py. Turns piano events into a WAV holding the PianoDisc data signal, with any
// accompaniment (voice, strings, band) on the left channel, which PianoDisc sends to the speakers:
// right channel, half-cycles of 5.5 samples (bit 1) or 11 samples (bit 0) at 44.1 kHz.
(() => {
  const RATE = 44100,
    UNIT = 5.5,
    LEVEL = 0.115,
    PEDAL = 192,
    FLOOR = 20;

  // Loudness changes how hard keys strike. The signal level and pedal never change.
  const soften = (v, loud) => (loud >= 1 || v <= FLOOR ? v : Math.round(FLOOR + (v - FLOOR) * Math.max(0, loud)));

  // What is sounding at `ms`: used to let go of everything before a pause, skip or seek.
  function stateAt(events, ms) {
    const held = new Set();
    let t = 0,
      pedal = false;
    for (let i = 0; i < events.length; i += 3) {
      t += events[i];
      if (t >= ms) break;
      if (events[i + 1] === PEDAL) pedal = events[i + 2] > 0;
      else if (events[i + 2]) held.add(events[i + 1]);
      else held.delete(events[i + 1]);
    }
    return { held: [...held], pedal };
  }

  // speed: 1 as played, 0.5 half as fast. `from` and `seconds` are always times in the song as played.
  // It moves the notes only, so a backing needs speed 1.
  // backing: 16-bit samples at 44.1 kHz, [left, right]. The speakers get them as one. shift: ms to delay them, to line the speakers up with the keys.
  // level: how loud they are.
  // release: keys to lift first. lead: seconds of idle carrier so the piano can lock on before `from` (ms).
  function encode({
    events = [],
    from = 0,
    release = [],
    loud = 1,
    lead = 1.3,
    seconds = 0,
    backing = null,
    shift = 0,
    level = 1,
    speed = 1,
  }) {
    const queue = [],
      at = (s, status, key, value) => queue.push([Math.round(s * RATE), status, key, value]);
    for (const key of release) at(lead - 0.5, 0x90, key, 0);
    at(lead - 0.5, 0xb0, 64, 0);
    if (from > 0 && stateAt(events, from).pedal) at(lead - 0.1, 0xb0, 64, 127);
    let t = 0;
    const down = new Set();
    for (let i = 0; i < events.length; i += 3) {
      t += events[i];
      if (t < from) continue;
      const key = events[i + 1],
        value = events[i + 2],
        s = lead + (t - from) / 1000 / speed;
      if (key === PEDAL) at(s, 0xb0, 64, value);
      else {
        at(s, 0x90, key, value ? soften(value, loud) : 0);
        value ? down.add(key) : down.delete(key);
      }
    }
    const body = lead + Math.max(seconds - from / 1000, (t - from) / 1000, 0) / speed;
    for (const key of down) at(body, 0x90, key, 0);
    at(body, 0xb0, 64, 0);

    const frames = Math.ceil((body + 0.8) * RATE),
      wide = !!backing || frames < RATE * 480; // 8-bit keeps long pieces small
    const bytes = wide ? 2 : 1,
      buffer = new ArrayBuffer(44 + frames * 2 * bytes),
      view = new DataView(buffer);
    const text = (o, s) => [...s].forEach((c, i) => view.setUint8(o + i, c.charCodeAt(0)));
    text(0, 'RIFF');
    view.setUint32(4, 36 + frames * 2 * bytes, true);
    text(8, 'WAVEfmt ');
    view.setUint32(16, 16, true);
    view.setUint16(20, 1, true);
    view.setUint16(22, 2, true);
    view.setUint32(24, RATE, true);
    view.setUint32(28, RATE * 2 * bytes, true);
    view.setUint16(32, 2 * bytes, true);
    view.setUint16(34, 8 * bytes, true);
    text(36, 'data');
    view.setUint32(40, frames * 2 * bytes, true);
    const out = wide ? new Int16Array(buffer, 44) : new Uint8Array(buffer, 44);
    const zero = wide ? 0 : 128,
      peak = LEVEL * (wide ? 32767 : 127);
    if (!wide) out.fill(128);

    const units = [];
    let head = 0,
      next = 0,
      running = 0,
      side = 1,
      edge = 2 * UNIT,
      cursor = 0;
    const byte = v => {
      units.push(1);
      for (let b = 7; b >= 0; b--) units.push((v >> b) & 1 ? 1 : 2);
    };
    while (edge < frames) {
      const whole = Math.floor(edge),
        full = zero + Math.round(side * peak);
      for (let i = cursor; i < whole; i++) out[2 * i + 1] = full;
      out[2 * whole + 1] = zero + Math.round(side * (2 * (edge - whole) - 1) * peak);
      cursor = whole + 1;
      side = -side;
      while (next < queue.length && queue[next][0] <= edge) {
        const [, status, key, value] = queue[next++];
        if (status !== running) byte(status);
        running = status;
        byte(key);
        byte(value);
      }
      if (head < units.length) edge += units[head++] * UNIT;
      else {
        if (head) {
          units.length = head = 0;
        }
        running = 0;
        edge += 2 * UNIT;
      }
    }
    for (let i = cursor; i < frames; i++) out[2 * i + 1] = zero + Math.round(side * peak);
    if (backing) {
      const skip = Math.round((from / 1000 - lead - shift / 1000) * RATE),
        first = Math.max(0, Math.round(lead * RATE), -skip);
      const [left, right] = backing,
        last = Math.min(frames, left.length - skip);
      for (let i = first; i < last; i++)
        out[2 * i] = Math.max(
          -32767,
          Math.min(32767, ((left[i + skip] + right[i + skip]) / 2) * level * Math.min(1, (i - first) / 882)),
        );
    }
    return buffer;
  }

  if (typeof WorkerGlobalScope !== 'undefined' && self instanceof WorkerGlobalScope) {
    self.onmessage = ({ data: { id, job } }) => {
      try {
        const wav = encode(job);
        self.postMessage({ id, wav }, [wav]);
      } catch (error) {
        self.postMessage({ id, error: String(error) });
      }
    };
  }
  // Reads a .notes file; build.py describes the format.
  function parse(bytes) {
    const events = [];
    for (let i = 0; i < bytes.length; i += 2) {
      let wait = 0,
        shift = 0;
      while (bytes[i] > 127) {
        wait |= (bytes[i++] & 127) << shift;
        shift += 7;
      }
      events.push(wait | (bytes[i++] << shift), bytes[i], bytes[i + 1]);
    }
    return events;
  }

  globalThis.PianoSignal = { encode, stateAt, soften, parse };
})();
