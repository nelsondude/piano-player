// The Turso database with the people who have a code, and their favorites.
import { createClient } from '@libsql/client/web';

export const SCHEMA = [
  'create table if not exists people (id text primary key, name text not null, code text not null unique)',
  `create table if not exists favorites (person text not null, song text not null, added integer not null,
    primary key (person, song)) without rowid`,
];

let client;
export const database = () =>
  (client ??= createClient({ url: process.env.TURSO_DATABASE_URL, authToken: process.env.TURSO_AUTH_TOKEN }));
// dev.mjs and the tests keep it in a file, which this small client can't open.
export const useDatabase = other => (client = other);
