// Checks the virtual piano's fast reverb against plain convolution, across the edges of its blocks:  npm test
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import vm from 'node:vm';
import { test } from 'vite-plus/test';

test('the fast reverb matches plain convolution', async () => {
  const context = vm.createContext({ postMessage() {}, onmessage: null });
  vm.runInContext(
    (await readFile(new URL('../public/mixer.js', import.meta.url), 'utf8')) +
      ';globalThis.kit = { room, halls, actions, samples };',
    context,
  );
  const { room, halls, actions, samples } = context.kit;
  const decay = 0.5,
    wet = 0.3,
    frames = 44100 * 9,
    hall = room(decay);
  const click = new Float32Array(64);
  click[1] = 1;
  samples.set('click', [click, click.map(x => x * -0.5)]);
  const { step } = halls(decay),
    hits = [1000, step - 700, step + 5, 2 * step - 1]; // around the block edges
  const sounds = hits.map(at => ({
    id: 'click',
    at: at / 44100,
    end: Infinity,
    fade: 0.1,
    over: (at + 60) / 44100,
    rate: 1,
    gain: 0.5,
  }));
  actions.open({ job: 1, sounds, frames, master: 1, timbre: 0, wet, decay, sway: 0 });
  const got = new Float64Array(frames * 2);
  for (let first = 0; first < frames; first += step)
    got.set(new Int16Array(actions.block({ job: 1, volume: 0 }).pcm), first * 2);
  const want = new Float64Array(frames * 2);
  for (const at of hits)
    for (const [side, size] of [
      [0, 0.5],
      [1, -0.25],
    ]) {
      want[2 * (at + 1) + side] += size;
      hall[side].forEach((x, i) => (want[2 * (at + 1 + i) + side] += x * size * wet));
    }
  let worst = 0;
  for (let i = 0; i < frames * 2 - 80000; i++) worst = Math.max(worst, Math.abs(got[i] / 32767 - want[i]));
  assert.ok(worst < 1e-4, `off by ${worst}`);
});
