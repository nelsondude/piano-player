// A person's favorites. GET reads them, and POST { add: [ids], remove: [ids] } changes them. Both answer
// { id, name, songs }, or {} for someone who came in with the family password.
import { visitor } from '../access.js';
import { database } from '../database.js';

const answer = (body, status = 200) => Response.json(body, { status, headers: { 'cache-control': 'no-store' } });
const ids = list => Array.isArray(list) && list.length <= 5000 && list.every(id => /^[\w.-]{1,120}$/.test(id));
const list = person => ({ sql: 'select song from favorites where person = ? order by added, song', args: [person] });
const reply = ({ id, name }, { rows }) => answer({ id, name, songs: rows.map(row => row.song) });

export async function GET(request) {
  const person = await visitor(request);
  if (!person) return answer({ error: 'Password needed.' }, 401);
  if (!person.id) return answer({});
  return reply(person, await database().execute(list(person.id)));
}
export async function POST(request) {
  const person = await visitor(request);
  if (!person?.id) return answer({ error: 'Sign in with your code.' }, 401);
  const { add = [], remove = [] } = (await request.json().catch(() => null)) ?? {};
  if (!ids(add) || !ids(remove)) return answer({ error: 'Those are not songs.' }, 400);
  const results = await database().batch(
    [
      {
        sql: 'insert or ignore into favorites select ?, value, ? from json_each(?)',
        args: [person.id, Date.now(), JSON.stringify(add)],
      },
      {
        sql: 'delete from favorites where person = ? and song in (select value from json_each(?))',
        args: [person.id, JSON.stringify(remove)],
      },
      list(person.id),
    ],
    'write',
  );
  return reply(person, results[2]);
}
