// Copies new and changed backing tracks to the private Blob store, and removes those no longer used. build.py runs it.
// backing/uploaded.json records what is there, because listing the store counts towards the free plan's monthly limit.
import { readFile, readdir, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { del, put } from '@vercel/blob';

process.loadEnvFile(new URL('.env.local', import.meta.url)); // from `npx vercel env pull`
const token = process.env.BLOB_READ_WRITE_TOKEN;
if (!token) throw Error('BLOB_READ_WRITE_TOKEN is missing. Run: npx vercel env pull');
const folder = new URL('backing/', import.meta.url),
  record = new URL('uploaded.json', folder);
const done = JSON.parse(await readFile(record, 'utf8').catch(() => '{}'));
const save = () => writeFile(record, JSON.stringify(done, null, 1));
const names = (await readdir(folder)).filter(name => name.endsWith('.band'));
for (const name of names) {
  const body = await readFile(new URL(encodeURIComponent(name), folder)),
    version = createHash('sha256').update(body).digest('hex').slice(0, 8);
  if (done[name] === version) continue;
  await put(name, body, { access: 'private', token, allowOverwrite: true, contentType: 'application/octet-stream' });
  done[name] = version;
  await save();
  console.log('Uploaded', name);
}
for (const name of Object.keys(done).filter(name => !names.includes(name))) {
  await del(name, { token });
  delete done[name];
  await save();
  console.log('Removed', name);
}
