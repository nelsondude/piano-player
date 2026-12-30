// Favorites. They are kept on this device, and for someone who signed in with a code of their own, in their account too.
// A change counts here at once and is sent when there is internet. Hearts from before signing in join the account.
'use strict';
const EMPTY = { owner: null, name: '', changes: {} }; // changes: song id to true or false, still to be sent
const account = () => ({ ...EMPTY, ...saved('account', EMPTY) }); // read each time: another tab may have changed it
let signedIn = null; // whether a code was used. null until the site has said
let syncing = null,
  another = false;

function showLoved() {
  $('love').setAttribute('aria-pressed', loved.has(current?.song.id));
  if (!songs.length) return; // still loading
  if (view === 'loved') list();
  else if (!view && !$('home').hidden) home();
  for (const li of $('list').children) heart(li.lastChild, li.dataset.id);
}
function showAccount() {
  const { owner, name } = account(),
    on = signedIn ?? !!owner;
  $('signedin').hidden = !on;
  $('signin').hidden = signedIn !== false;
  $('who').textContent = name;
}
function love(id) {
  const on = !loved.has(id),
    mine = account();
  on ? loved.add(id) : loved.delete(id);
  save('loved', [...loved]);
  if (mine.owner) save('account', { ...mine, changes: { ...mine.changes, [id]: on } });
  showLoved();
  if (signedIn) sync();
}
async function askAccount(options) {
  const reply = await fetch('/api/favorites', { cache: 'no-store', signal: AbortSignal.timeout(10000), ...options });
  if (!reply.ok) throw Error(`Favorites answered ${reply.status}`);
  return reply.json();
}
async function exchange() {
  let theirs = await askAccount();
  signedIn = !!theirs.id;
  if (!signedIn) return;
  let mine = account();
  if (mine.owner !== theirs.id) {
    // Hearts without an owner are this person's. Those of someone else who was signed in here are not.
    const changes = mine.owner ? {} : Object.fromEntries([...loved].map(id => [id, true]));
    mine = { owner: theirs.id, changes };
  }
  save('account', { ...mine, name: theirs.name || mine.name });
  const sent = Object.entries(mine.changes);
  if (sent.length) {
    const which = on => sent.filter(([, value]) => value === on).map(([id]) => id);
    theirs = await askAccount({
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ add: which(true), remove: which(false) }),
    });
  }
  const now = account(); // hearts may have been tapped meanwhile
  if (now.owner !== theirs.id) return;
  for (const [id, on] of sent) if (now.changes[id] === on) delete now.changes[id];
  save('account', now);
  const all = new Set(theirs.songs);
  for (const [id, on] of Object.entries(now.changes)) on ? all.add(id) : all.delete(id);
  const same = all.size === loved.size && [...all].every(id => loved.has(id));
  if (same) return;
  loved.clear();
  for (const id of all) loved.add(id);
  save('loved', [...loved]);
  showLoved();
}
// One at a time; asking during one runs it once more after.
function sync() {
  another = !!syncing;
  return (syncing ??= exchange()
    .catch(error => console.warn(error)) // no internet, usually. The changes wait
    .then(() => {
      syncing = null;
      showAccount();
      if (another) return sync();
    }));
}
$('signout').onclick = async () => {
  await sync();
  const waiting = Object.keys(account().changes).length;
  if (waiting && !confirm('Some favorites haven’t reached your account yet, and would be lost. Sign out anyway?'))
    return;
  try {
    const reply = await fetch('/logout', { method: 'POST' });
    if (!reply.ok) throw Error();
  } catch {
    return alert('Signing out needs internet. Try again when you’re connected.');
  }
  save('account', EMPTY);
  save('loved', []); // they are in the account, and the next person here has their own
  location.reload();
};
addEventListener('online', sync);
document.addEventListener('visibilitychange', () => document.hidden || sync());
showAccount();
sync();
