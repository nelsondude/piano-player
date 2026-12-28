// Publishes station.json, the pieces by Aria, to the private Blob store. station.py runs it; api/station.js sends it.
import { readFile } from 'node:fs/promises';
import { put } from '@vercel/blob';

process.loadEnvFile(new URL('.env.local', import.meta.url)); // from `npx vercel env pull`
await put('station.json', await readFile(new URL('station.json', import.meta.url)), {
  access: 'private',
  token: process.env.BLOB_READ_WRITE_TOKEN,
  allowOverwrite: true,
  contentType: 'application/json',
  cacheControlMaxAge: 60,
});
console.log('Published');
