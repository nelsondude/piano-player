// node signal.mjs SHARD SHARDS | python check: writes each encoded song to stdout as length-prefixed JSON + WAV.
import '../public/encoder.js'; import { readFileSync, writeSync } from 'node:fs';
const [k, n] = process.argv.slice(2).map(Number), dir = new URL('../public/songs/', import.meta.url);
const all = JSON.parse(readFileSync(new URL('catalog.json', dir))).filter((_, i) => i % n === k);
const send = b => { let o = 0; while (o < b.length) { try { o += writeSync(1, b, o); } catch (e) { if (e.code !== 'EAGAIN') throw e; } } };
for (const s of all) {
  const events = PianoSignal.parse(readFileSync(new URL(`${s.id}.notes`, dir))), wav = Buffer.from(PianoSignal.encode({ events, seconds: s.seconds, speed: Number(process.env.SPEED ?? 1) }));
  const head = Buffer.from(JSON.stringify({ id: s.id, size: wav.length }) + '\n'); send(head); send(wav);
}
