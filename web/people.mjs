// Who has a code of their own for the site:
//   node people.mjs                 lists them
//   node people.mjs add "Name"      adds someone, or gives them a new code, which signs out their devices
//   node people.mjs rename id "Name"
//   node people.mjs remove id       their code stops working. Their favorites stay, for if they are added again
// Codes are written to .local/people.txt (not in Git). The database only has their hashes.
import { randomInt } from 'node:crypto';
import { chmod, mkdir, readFile, writeFile } from 'node:fs/promises';
import { createClient } from '@libsql/client';
import { hashCode } from './access.js';
import { SCHEMA } from './database.js';

if (!process.env.TURSO_DATABASE_URL)
  // The token is a secret in Vercel, which never shows it again, so this Mac has its own copy.
  for (const name of ['.env.turso', '.env.local']) process.loadEnvFile(new URL(name, import.meta.url));
const { TURSO_DATABASE_URL: url, TURSO_AUTH_TOKEN: authToken } = process.env;
if (!url) throw Error('TURSO_DATABASE_URL is missing. Run: npx vercel env pull');
if (!authToken && !url.startsWith('file:')) throw Error('TURSO_AUTH_TOKEN is missing from .env.turso.');
const db = createClient({ url, authToken }),
  file = new URL(process.env.CODES ?? '../.local/people.txt', import.meta.url);
await db.batch(SCHEMA, 'write');

const LETTERS = 'ABCDEFGHJKMNPQRSTUVWXYZ23456789'; // none that look alike
const newCode = () =>
  Array.from({ length: 3 }, () => Array.from({ length: 4 }, () => LETTERS[randomInt(LETTERS.length)]).join('')).join(
    '-',
  );
async function note(id, line) {
  const lines = (await readFile(file, 'utf8').catch(() => '')).split('\n').filter(l => l && !l.startsWith(id + '\t'));
  if (line) lines.push(line);
  await mkdir(new URL('.', file), { recursive: true });
  await writeFile(file, lines.map(l => l + '\n').join(''), { mode: 0o600 });
  await chmod(file, 0o600);
}
const one = ({ rowsAffected }, id) => {
  if (!rowsAffected) throw Error(`There is nobody called ${id}.`);
};

const [action = 'list', who = '', name = ''] = process.argv.slice(2);
if (action === 'add' && who.trim()) {
  const id = who
    .normalize('NFD')
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-|-$/g, '');
  if (!id) throw Error('The name needs a letter from a to z.');
  const code = newCode();
  await note(id, `${id}\t${code}`); // first, so a code that works is always written down
  await db.execute({
    sql: 'insert into people values (?, ?, ?) on conflict (id) do update set name = excluded.name, code = excluded.code',
    args: [id, who.trim(), await hashCode(code)],
  });
  console.log(`${who.trim()} has a new code, in ${file.pathname}`);
} else if (action === 'rename' && name.trim()) {
  one(await db.execute({ sql: 'update people set name = ? where id = ?', args: [name.trim(), who] }), who);
} else if (action === 'remove' && who) {
  one(await db.execute({ sql: 'delete from people where id = ?', args: [who] }), who);
  await note(who);
} else if (action !== 'list') throw Error('Use: add "Name", rename id "Name", remove id, or list');
const { rows } = await db.execute(
  'select id, name, (select count(*) from favorites where person = id) as favorites from people order by name',
);
for (const { id, name, favorites } of rows) console.log(`${id}: ${name}, ${favorites} favorites`);
