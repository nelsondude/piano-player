// Drives the real site in a browser, muted. Start `SITE_PASSWORD=test-pass node dev.mjs` first, then:
//   node test/site.mjs people|browse|favorites|about|links|play|taps|radio|queue|speed|align|offline|parts|virtual|seek|tone|rhodes|downloads  mini|se|chrome
import assert from 'node:assert/strict';
import { chromium, webkit, devices } from 'playwright-core';

const [test = 'browse', screen = 'mini'] = process.argv.slice(2);
const url = process.env.SITE ?? 'http://localhost:4173';
const phone = screen !== 'chrome';
const screens = {
  mini: devices['iPhone 13 Mini'],
  se: { ...devices['iPhone SE'], viewport: { width: 320, height: 568 } },
  chrome: { viewport: { width: 1280, height: 800 } },
};
const browser = phone ? await webkit.launch({ executablePath: process.env.WEBKIT }) : await chromium.launch({ channel: 'chrome', args: ['--mute-audio'] });
const context = await browser.newContext(screens[screen]);
await context.addInitScript(phone => {
  try { localStorage.opened = 'true'; } catch {}                      // about:blank has none
  const play = HTMLMediaElement.prototype.play;
  HTMLMediaElement.prototype.play = function () {
    if (phone) this.muted = true;                                   // Chrome has --mute-audio, and runs muted players slowly
    return play.call(this);
  };
  window.ends = 0;
  document.addEventListener('ended', () => window.ends++, true);
}, phone);
const page = await context.newPage();
page.setDefaultTimeout(8000);
const errors = [];
page.on('pageerror', error => errors.push(error.message));

const now = () =>
  page.evaluate(() => ({
    title: $('title').textContent, state: $('state').textContent, button: $('play').getAttribute('aria-label'),
    sound: audio.paused ? 'none' : audio.src === live ? 'song' : 'other', ms: position(), view, count: $('count').textContent,
    songs: $('list').children.length, rows: $('rows').children.length, y: scrollY, queue: queue.length, ends,
    wide: document.documentElement.scrollWidth - innerWidth,
  }));
const wait = ms => page.waitForTimeout(ms);
const until = (check, what) => page.waitForFunction(check, null, { timeout: 12000 }).catch(() => assert.fail('never: ' + what));
const playing = () => until(() => playing && audio.src === live && audio.currentTime > 0, 'song playing');
const toggle = () => page.evaluate(() => $('play').click());
const nearEnd = seconds =>
  page.evaluate(left => {
    $('seek').value = $('seek').max - left;
    for (const type of ['input', 'change']) $('seek').dispatchEvent(new Event(type));
  }, seconds);
const open = name => page.click(`#home .open:has-text("${name}")`);
const back = () => page.click('#back');

const tests = {
  async people() {
    const count = () => page.evaluate(() => ({ all: songs.length, shown: offered().length, row: $('home').textContent }));
    const before = await count();
    assert.equal(before.shown, before.all);
    assert.ok(await page.evaluate(() => (begin({ id: 'artist:Piano Player' }), generated(queue[at + 1] ?? queue[at]))));
    await playing();
    await page.click('#peoplerow');
    const after = await count();
    assert.ok(after.shown < after.all && after.row.includes(`${after.shown} songs`), 'the count follows');
    assert.equal(await page.evaluate(() => queue.filter(generated).length), 1, 'only the song playing now stays');
    assert.ok(await page.evaluate(() => songs.filter(s => s.captured).every(s => offered().includes(s))), 'people on a Disklavier stay');
    await page.evaluate(() => $('next').click());
    await until(() => playing && !generated(current.song), 'a pianist next');
    await page.fill('#search', 'bembe');
    assert.equal((await now()).songs, 0);
    await page.fill('#search', '');
    await page.reload();
    await page.waitForSelector('#home .row');
    assert.equal((await count()).shown, after.shown, 'remembered');
    await page.click('#peoplerow');
    assert.equal((await count()).shown, before.all);
  },
  async browse() {
    await open('Relaxing Piano Solo');
    const all = await now();
    assert.equal(all.songs, parseInt(all.count));
    assert.match(await page.getAttribute('#listlink', 'href'), /spotify\.com\/playlist\/\w{22}$/);
    await page.click('#moods button:has-text("Calm")');
    await page.selectOption('#sort', 'short');
    const calm = await now();
    assert.ok(calm.songs > 0 && calm.songs < all.songs);
    const lengths = await page.$$eval('#list time', all => all.map(t => t.textContent.split(':').reduce((m, s) => m * 60 + +s, 0)));
    assert.deepEqual(lengths, [...lengths].sort((a, b) => a - b));

    await page.evaluate(() => scrollTo(0, 900));
    await page.click('#start');                                     // stays in reach while scrolled
    await playing();
    assert.equal((await now()).queue, calm.songs);
    if (phone) {
      const { y } = await now();
      await page.click('#open');
      await wait(400);
      await page.goBack();
      await wait(300);
      assert.equal((await now()).y, y);
    }
    await back();
    await open('Artists');
    await page.evaluate(() => scrollTo(0, 700));
    await page.locator('#rows .open').nth(14).click();
    assert.match((await now()).view, /^artist:/);
    await back();
    await wait(200);
    assert.equal((await now()).y, 700);
    await page.fill('#search', 'jobim');
    assert.equal((await now()).rows, 1);
    await back();

    await open('Recorded on a real piano');
    assert.ok((await now()).songs >= 58);
    await back();

    await page.click('#home .tiles a:has-text("Voice")');            // by what plays with the piano
    const sung = await now();
    assert.ok(sung.view === 'with:Voice' && sung.songs > 0);
    assert.equal(await page.locator('#list li i:text-is("Voice")').count(), sung.songs, 'as their tags say');
    assert.equal(await page.locator('#list li[data-id=coldplay-yellow]').count(), 1);
    await back();

    await page.evaluate(() => go('all'));                           // by when songs were added
    const order = async value => { await page.selectOption('#sort', value); return page.evaluate(() => [...$('list').children].map(li => songs.find(s => s.id === li.dataset.id).added)); };
    const newest = await order('new'), oldest = await order('old');
    assert.deepEqual(newest, [...newest].sort((a, b) => b - a));
    assert.deepEqual(oldest, [...newest].reverse());
    assert.ok(newest[0] > newest.at(-1) && newest.every(Boolean));
    await back();

    await open('Added from YouTube');                               // newest first, without asking the helper
    assert.deepEqual(await page.evaluate(() => [...$('list').children].map(li => li.dataset.id)),
      await page.evaluate(() => songs.filter(s => s.pasted).sort((a, b) => b.added - a.added).map(s => s.id)));
    assert.ok((await now()).songs > 0);
    await back();

    await page.fill('#search', 'chopin');
    const found = await now();
    assert.ok(found.songs > 0);
    await page.locator('#rows .open').first().click();
    await page.goBack();
    await wait(200);
    assert.equal(await page.inputValue('#search'), 'chopin');
    assert.equal((await now()).queue, calm.songs, 'looking around leaves the queue alone');
    await page.fill('#search', 'zzzz');
    assert.match(await page.textContent('#note'), /Nothing matches/);
    await page.fill('#search', '');

    await page.click('#home .tiles a >> nth=0');
    await page.locator('#list .heart').first().click();
    await page.reload();
    await page.waitForSelector('#list li');
    await back();
    assert.match(await page.textContent('#home .row:has-text("Favorites")'), /1 song$/);
    await page.click('#home .row:has-text("Favorites") .go');                         // plays favorites in one tap
    await playing();
    assert.equal((await now()).queue, 1);
    await page.goto(url + '/#genre%3Anope');
    await page.reload();
    await page.waitForSelector('#home .row');
    assert.equal((await now()).view, '');
  },
  async links() {
    const hash = () => page.evaluate(() => location.hash), length = () => page.evaluate(() => history.length);
    const loaded = () => until(() => songs.length && !$('play').disabled && onScreen === asked(), 'the view');
    const shown = () => page.$$eval('#list b', all => all.map(b => b.textContent));
    const popped = async () => { await page.goBack(); await wait(350); };

    // Filters and search are kept in place; Back leaves the view, and a reload keeps it.
    await page.click('#home .tiles a:has-text("Jazz")');
    const before = await length();
    await page.click('#moods button:has-text("Calm")');
    await page.selectOption('#sort', 'short');
    await page.locator('#search').pressSequentially('b');
    assert.equal(await hash(), '#genre:jazz?q=b&mood=calm&sort=short');
    assert.equal(await length(), before);
    const jazz = await shown();
    const down = await page.evaluate(() => (scrollTo(0, 300), scrollY)); // a short list on a tall screen may not scroll
    await wait(400);
    await page.reload();
    await loaded();
    assert.deepEqual(await shown(), jazz);
    assert.deepEqual(await page.evaluate(() => [$('search').value, mood, $('sort').value, scrollY]), ['b', 'calm', 'short', down]);
    await popped();
    assert.deepEqual([await hash(), (await now()).view], ['', '']);
    await page.goForward();
    await wait(300);
    assert.deepEqual(await shown(), jazz);

    // Opened from elsewhere: names with accents and other spellings, links from before, and what is gone.
    const visitAs = async link => { await page.goto('about:blank'); await page.goto(url + '/' + link); await loaded(); return now(); };
    const chopin = await visitAs('#artist:Fr%C3%A9d%C3%A9ric%20Chopin');
    assert.ok(chopin.songs > 10);
    assert.equal((await visitAs('#artist%3AFr%C3%A9d%C3%A9ric%20Chopin')).songs, chopin.songs);
    assert.equal((await visitAs('#artist:frederic%20chopin')).songs, chopin.songs);
    await back();                                                   // nothing of ours before it, so home
    assert.deepEqual([page.url(), (await now()).view], [url + '/', '']);
    for (const gone of ['#song:nope', '#list:Nope', '#%E0%A4%A', '#constructor']) {
      assert.equal((await visitAs(gone)).view, '');
      assert.match(await page.textContent('#note'), /isn’t here any more/);
    }
    await page.fill('#search', 'chopin');
    assert.equal(await hash(), '#?q=chopin');
    await visitAs('#artist:Piano%20Player');
    await back();
    await page.click('#peoplerow');
    await visitAs('#artist:Piano%20Player');
    assert.match(await page.textContent('#note'), /Only real pianists/);
    await page.click('#peoplerow');
    assert.equal((await now()).view, 'artist:Piano Player');

    // A song's link shows it without playing; pressing play carries on with its genre.
    const [one, two] = await page.evaluate(() => songs.filter(s => s.genre === 'jazz' && s.lists && s.seconds > 60 && !s.composer.includes(',') && artists().find(([n]) => n === s.composer)[1] > 1).map(s => ({ id: s.id, title: s.title, composer: s.composer })));
    const link = '#song:' + one.id;
    await visitAs(link);
    assert.deepEqual([await page.textContent('#name'), await page.textContent('#count'), (await now()).sound], [one.title, one.composer, 'none']);
    assert.ok((await page.locator('#more .row').count()) >= 3);
    if (process.env.SHOT) await page.screenshot({ path: process.env.SHOT });
    await page.click('#start');
    await playing();
    assert.deepEqual([(await now()).title, await page.evaluate(() => source.id)], [one.title, 'genre:jazz']);

    // A link opened while it plays leaves the music alone.
    const sound = await page.evaluate(() => live);
    await page.evaluate(to => (location.hash = to), 'song:' + two.id);
    await until(() => view.startsWith('song:') && $('name').textContent !== $('title').textContent, 'the other song');
    assert.deepEqual([(await now()).title, (await now()).sound, await page.evaluate(() => live)], [one.title, 'song', sound]);

    if (phone) {                                                    // the open player has the address of its song
      await page.evaluate(() => go('mood:calm'));
      await page.evaluate(() => scrollTo(0, 500));
      await page.click('#open');
      await wait(400);
      assert.equal(await hash(), link);
      assert.match(await page.title(), new RegExp('^' + one.title.slice(0, 5).replace(/\W/g, '.')));
      const entries = await length();
      await page.evaluate(() => $('next').click());
      await until(`playing && location.hash === '#song:' + current.song.id && current.song.id !== ${JSON.stringify(one.id)}`, 'the address of the next song');
      assert.equal(await length(), entries);
      if (process.env.SHOT) await page.screenshot({ path: process.env.SHOT.replace('.png', '-player.png') });
      const at = await hash();
      await page.reload();
      await until(() => playerOpen(), 'the player again');
      assert.deepEqual([await hash(), (await now()).sound, (await now()).view], [at, 'none', 'mood:calm']);
      await page.click('#composer a');                              // to the artist, and back to the player, and to the songs
      await until(() => view.startsWith('artist:') && !playerOpen(), 'the artist');
      await wait(350);
      await popped();
      assert.deepEqual([await hash(), await page.evaluate(() => playerOpen())], [at, true]);
      await page.click('#close');
      await wait(400);
      assert.deepEqual([await hash(), (await now()).view, (await now()).y], ['#mood:calm', 'mood:calm', 500]);
      await page.click('#open');
      await wait(400);
      await page.click('#title a');
      await until(() => view.startsWith('song:') && !playerOpen(), 'the page of the song');
      await popped();
      await page.click('#from');
      await until(() => view === 'genre:jazz' && !playerOpen(), 'where the music is from');
      await page.evaluate(() => { localStorage.removeItem('last'); });
    } else {
      await page.click('#composer a');
      await until(() => view.startsWith('artist:'), 'the artist');
    }

    // The copied link.
    await page.evaluate(() => { window.sent = null; Object.defineProperty(navigator, 'share', { configurable: true, value: async x => (window.sent = x) }); $('share').click(); });
    assert.match(await page.evaluate(() => sent.url), /\/song\/[\w-]+$/);
    const sent = await page.evaluate(() => sent.url);
    await page.goto(sent);
    await loaded();
    assert.equal((await now()).view, 'song:' + sent.split('/').pop());
    await visitAs('');
    await page.fill('#search', sent);                               // pasted into the app
    assert.equal((await now()).view, 'song:' + sent.split('/').pop());

    // Before signing in: the password page passes the link on, also after a wrong password.
    await context.clearCookies();
    await page.goto('about:blank');
    await page.goto(url + '/#artist:Fr%C3%A9d%C3%A9ric%20Chopin?sort=long');
    for (const password of ['wrong', process.env.SITE_PASSWORD ?? 'test-pass']) {
      await page.fill('#p', password);
      await page.click('button');
      await page.waitForLoadState();
    }
    await loaded();
    assert.deepEqual([(await now()).view, await page.evaluate(() => sort)], ['artist:Frédéric Chopin', 'long']);

    // A shared song says what it is without the password, and opens after it.
    await context.clearCookies();
    await page.goto(url + '/song/goo-goo-dolls-iris');
    assert.equal(await page.getAttribute('meta[property="og:title"]', 'content'), 'Iris · Goo Goo Dolls · Matt Hansen');
    assert.match(await page.getAttribute('meta[property="og:image"]', 'content'), /ytimg|preview\.png/);
    await page.fill('#p', process.env.SITE_PASSWORD ?? 'test-pass');
    await page.click('button');
    await page.waitForLoadState();
    await loaded();
    assert.equal((await now()).view, 'song:goo-goo-dolls-iris');

    // The performer has a view apart from the artist.
    await visitAs('#performer:Matt%20Hansen');
    assert.ok((await now()).songs >= 2);
    assert.equal((await visitAs('#artist:Goo%20Goo%20Dolls')).songs, 1);

    // Without internet.
    if (process.env.SERVER) {
      await page.waitForFunction(() => navigator.serviceWorker.controller, null, { timeout: 8000 });
      await until(async () => (await (await caches.open('shell')).keys()).length >= 18, 'the site saved');
      await goOffline();
      assert.equal((await visitAs(link)).view, 'song:' + one.id);
    }
  },
  async favorites() {                                               // needs Ann and Bob: see "favorites" in web/README.md
    const codes = Object.fromEntries(process.env.CODES.split(',').map(pair => pair.split('=')));
    const as = async (p, code) => {
      await p.goto(url + '/login');
      await p.fill('#p', code);
      await p.click('button');
      await p.waitForSelector('#home .row');
      await settled(p);
    };
    const settled = p => p.waitForFunction(() => account().owner && !syncing && !Object.keys(account().changes).length);
    const hearts = p => p.evaluate(() => [...loved].sort());
    const tap = (p, i) => p.evaluate(i => { love(songs[i].id); return songs[i].id; }, i);
    const phone2 = async () => {
      const other = await browser.newContext(screens[screen]);
      await other.addInitScript(() => { try { localStorage.opened = 'true'; } catch {} });
      const p = await other.newPage();
      p.on('pageerror', error => errors.push(error.message));
      return p;
    };
    await settled(page);
    const before = p => p.evaluate(() => save('account', EMPTY));   // as a device from when favorites had no account
    await before(page);
    const early = [await tap(page, 0), await tap(page, 1)].sort();
    await as(page, codes.ann);
    assert.deepEqual(await hearts(page), early, 'hearts from before signing in stay');
    assert.equal(await page.textContent('#who'), 'Ann');

    const second = await phone2();
    await as(second, process.env.SITE_PASSWORD ?? 'test-pass');
    await before(second);
    const own = await tap(second, 2);
    await as(second, codes.ann.toLowerCase());
    const joined = [...early, own].sort();
    assert.deepEqual(await hearts(second), joined, 'both devices add up');
    await page.evaluate(() => document.dispatchEvent(new Event('visibilitychange')));
    await page.waitForFunction(() => loved.size === 3);

    await second.context().setOffline(true);
    await tap(second, 0);
    const late = await tap(second, 3);
    await second.waitForFunction(() => !syncing);
    assert.equal(await second.evaluate(() => Object.keys(account().changes).length), 2, 'waiting to be sent');
    await tap(page, 4);
    await settled(page);
    await second.context().setOffline(false);
    await second.evaluate(() => sync());
    await settled(second);
    await page.reload();
    await page.waitForSelector('#home .row');
    await settled(page);
    assert.deepEqual(await hearts(page), await hearts(second), 'the same after being offline');
    assert.ok((await hearts(page)).includes(late) && (await hearts(page)).length === 4);
    await page.evaluate(() => go('loved'));
    assert.equal((await now()).songs, 4);
    await back();

    await page.locator('#account').scrollIntoViewIfNeeded();
    if (process.env.SHOT) await page.screenshot({ path: process.env.SHOT });
    await as(second, codes.bob);                                    // straight over, without signing out
    assert.deepEqual(await hearts(second), [], 'hearts of one person never reach another');
    await page.click('#signout');
    await page.waitForSelector('#p');
    await as(page, codes.bob);
    assert.deepEqual(await hearts(page), []);
    await second.context().clearCookies();                          // signed out elsewhere: an open page asks for a code
    await second.evaluate(() => { sync(); }).catch(() => {});
    await second.waitForSelector('#p');
    await second.close();
  },
  async about() {
    const text = where => page.textContent(where);
    const openFold = async (where, title) => { await page.click(`${where} summary:has-text("${title}")`); };
    const asked = [];
    page.on('request', r => r.url().endsWith('/about.json') && asked.push(r.url()));
    await page.evaluate(() => go('song:coldplay-yellow'));
    assert.equal(await page.locator('#more dl').count(), 0, 'closed at first');
    await openFold('#more', 'About this recording');
    await page.waitForSelector('#more dl');
    assert.match(await text('#more'), /Matt Hansen, Alex Wilke.*Notes played770/);
    assert.doesNotMatch(await text('#more'), /Transkun|transkun/, 'the settings wait for a second tap');
    await openFold('#more', 'How it was made');
    await page.waitForSelector('#more details details dl');
    assert.match(await text('#more'), /transkun 2.*Becruily Deux \(voice and piano\), overlap 8.*-18 LUFS/);
    if (process.env.SHOT) await page.screenshot({ path: process.env.SHOT, fullPage: true });

    await page.click('#list .song');                                // the player has them too, and keeps them open while it plays
    await playing();
    await page.evaluate(() => { if (!playerOpen()) openPlayer(); });
    await wait(500);
    await openFold('#about', 'About this recording');
    await page.waitForSelector('#about dl');
    await page.evaluate(() => show());
    assert.ok(await page.locator('#about dl').isVisible());
    if (process.env.SHOT) await page.locator('#about').scrollIntoViewIfNeeded().then(() => page.screenshot({ path: process.env.SHOT.replace('.png', '-player.png') }));
    await page.evaluate(() => $('next').click());
    await until(() => playing && current.song.id !== 'coldplay-yellow', 'the next song');
    assert.equal(await page.locator('#about dl').count(), 0, 'closed again for another song');

    for (const [id, how] of [[await page.evaluate(() => songs.find(s => s.captured).id), /Disklavier/], [await page.evaluate(() => songs.find(generated).id), /Composed by code/]]) {
      await page.evaluate(id => { reveal(false); go('song:' + id); }, id);
      await openFold('#more', 'About this recording');
      await openFold('#more', 'How it was made');
      await until(() => document.querySelector('#more details details').childElementCount > 1, 'how it was made');
      assert.match(await text('#more'), how);
    }
    assert.equal((await now()).wide, 0);
    if (phone) assert.ok(asked.length <= 1, 'fetched once');
  },
  async play() {
    await page.click('#home .go:not(.quiet)');
    await playing();
    await wait(1500);
    await toggle();
    const { ms, title } = await now();
    await until(() => audio.paused && $('state').textContent === 'Paused', 'silence after the keys are released');
    await toggle();
    await playing();
    assert.ok(Math.abs((await now()).ms - ms) < 1500, 'carries on from the same place');
    await page.evaluate(() => $('next').click());
    await until(`playing && $('title').textContent !== ${JSON.stringify(title)}`, 'next song');
    await wait(1000);
    const next = (await now()).title;
    await page.reload();
    await page.waitForSelector('#home .row');
    await until(() => current, 'last song offered');
    assert.equal((await now()).title, next);
    await toggle();
    await playing();
    await page.fill('#search', 'clair debussy');
    await page.click('#list .song');
    await until(() => playing && /Clair/.test($('title').textContent), 'picked song');
  },
  async taps() {
    await page.click('#home .go:not(.quiet)');
    await toggle();                                                 // while it is still getting ready
    await wait(1500);
    assert.equal((await now()).button, 'Play');
    await toggle();
    await playing();
    let on = true;
    for (const taps of [2, 3, 4, 5]) {
      for (let i = 0; i < taps; i++) {
        await toggle();
        on = !on;
        assert.equal((await now()).button, on ? 'Pause' : 'Play');
        await wait(60);
      }
      await wait(2800);
      assert.equal((await now()).sound, on ? 'song' : 'none', `${taps} fast taps`);
    }
  },
  async radio() {
    await page.evaluate(() => { window.requestAnimationFrame = () => 0; });   // a hidden page gets no animation frames
    await page.click('#home .go:not(.quiet)');
    for (let i = 0; i < 2; i++) {
      await playing();
      await until(() => ready, 'next song ready');
      const { title } = await now();
      await nearEnd(3);
      await until(`playing && $('title').textContent !== ${JSON.stringify(title)}`, 'the next song by itself');
    }
    assert.equal((await now()).ends, 0, 'audio never ends, so a locked phone keeps playing');
    await page.evaluate(() => { $('timer').value = '0'; $('timer').onchange(); });
    await nearEnd(2);
    await until(() => !playing && /timer/.test($('state').textContent), 'sleep timer');
  },
  async queue() {
    const next = () => page.evaluate(() => [1, 2, 3].map(i => upcoming(i).title));
    const add = n => page.locator('#list .queue').nth(n).click();
    const titles = () => page.$$eval('#list b', all => all.map(b => b.textContent));
    await page.click('#home .go:not(.quiet)');
    await playing();
    const size = (await now()).queue;
    await page.evaluate(() => go('captured'));
    const t = await titles(), playingNow = (await now()).title, pick = [4, 2, 7].filter(n => t[n] !== playingNow).slice(0, 2);
    for (const n of pick) await add(n);
    assert.deepEqual((await next()).slice(0, 2), pick.map(n => t[n]), 'in the order they were added');
    assert.equal((await now()).queue, size, 'no song twice');
    assert.equal(await page.locator('#list .queue[aria-pressed=true]').count(), 2);
    assert.match(await page.textContent('#upnext li'), /Queued/);
    await add(pick[0]);                                             // changed my mind
    assert.equal((await next())[0], t[pick[1]]);
    await add(pick[0]);
    await until(`ready?.song.title === ${JSON.stringify(t[pick[1]])}`, 'the queued song prepared');
    await nearEnd(3);
    await until(`playing && $('title').textContent === ${JSON.stringify(t[pick[1]])}`, 'the first queued song by itself');
    assert.equal((await next())[0], t[pick[0]]);
    await page.evaluate(() => go('mood:calm'));                     // another song picked by hand: the queue waits
    await page.locator('#list .song').nth(30).click();
    await playing();
    assert.equal((await next())[0], t[pick[0]]);
    await page.evaluate(() => $('shuffle').click());                // and survives shuffle being switched
    assert.equal((await next())[0], t[pick[0]]);
    await page.evaluate(() => $('next').click());
    await until(`playing && $('title').textContent === ${JSON.stringify(t[pick[0]])}`, 'the second queued song');
    assert.equal(await page.evaluate(() => waiting.length), 0);
  },
  async speed() {
    const drag = async (id, share) => {                             // a real drag, from where the slider is
      const box = await page.locator('#' + id).boundingBox(), y = box.y + box.height / 2;
      const now = await page.evaluate(id => ($(id).value - $(id).min) / ($(id).max - $(id).min), id);
      await page.mouse.move(box.x + 11 + (box.width - 22) * now, y);
      await page.mouse.down();
      await page.mouse.move(box.x + 11 + (box.width - 22) * share, y, { steps: 6 });
      await page.mouse.up();
    };
    const pace = async () => {                                      // song seconds that pass in a second of sound
      const read = () => page.evaluate(() => [position(), audio.currentTime * 1000]);
      await page.waitForFunction(() => playing && audio.src === live && audio.currentTime > LEAD + 0.2);
      const a = await read();
      await wait(1500);
      const b = await read();
      return (b[0] - a[0]) / (b[1] - a[1]);
    };
    const restarted = was => page.waitForFunction(was => playing && live !== was && audio.src === live, was);
    for (const backed of [false, true]) {
      await page.evaluate(backed => { const song = songs.find(s => !!s.backing === backed && s.seconds > 120); fill(song); play(song); }, backed);
      await until(`playing && !!current.song.backing === ${backed} && audio.src === live`, 'the song');
      if (phone && !backed) { await page.click('#open'); await wait(400); }
      await page.evaluate(() => play(current.song, 60000));
      await wait(1500);
      await playing();
      for (const [share, value] of [[0, 0.5], [1, 2], [1 / 3, 1]]) {
        const was = await page.evaluate(() => live), before = (await now()).ms;
        await drag('speed', share);
        assert.equal(await page.textContent('#speedvalue'), `${value * 100}%`);
        await restarted(was);
        assert.ok(Math.abs((await now()).ms - before) < 4000, 'same place in the song');
        assert.ok(Math.abs((await pace()) - value) < 0.1, `at ${value}`);
        const speakers = await page.evaluate(async () => {
          const wav = await (await fetch(live)).arrayBuffer(), small = new Uint8Array(wav)[34] === 8;   // long pieces are 8-bit
          const x = small ? new Uint8Array(wav, 44) : new Int16Array(wav, 44);
          return { heard: x.some((v, i) => i % 2 === 0 && v !== (small ? 128 : 0)), slider: !$('backing').hidden };
        });
        assert.deepEqual(speakers, { heard: backed && value === 1, slider: backed && value === 1 }, 'a backing track only as played');
        const { long, song, from } = await page.evaluate(() => ({ long: audio.duration, song: current.song.seconds, from: current.from / 1000 }));
        assert.ok(Math.abs(long - ((song - from) / value + 2.1)) < 1.5, `${long} s of sound`);
      }
    }
    await drag('speed', 0);
    await until(() => ready?.rate === 0.5, 'the next song prepared at this speed');
    await nearEnd(1);
    await until(() => playing && current.from === 0 && current.speed === 0.5, 'the next song at this speed');
  },
  async align() {                                                   // a listener whose speakers need to wait 230 ms
    await page.click('#home .go:not(.quiet)');
    await playing();
    const { title } = await now();
    await page.click('#connect');
    await page.click('#align');
    await page.click('#beat');
    const onBeat = () => until(() => playing && current.song === beats && audio.src === live, 'the beat');
    const gap = () => page.evaluate(async () => {                   // ms from the note in the events to the click in the real signal
      const x = new Int16Array(await (await fetch(live)).arrayBuffer(), 44);
      let first = 0, top = 0;
      for (let i = 0; i < x.length; i += 2) top = Math.max(top, Math.abs(x[i]));
      while (Math.abs(x[first]) < top / 3) first += 2;
      return { ms: first / 2 / 44.1 - (LEAD * 1000 + 1000), top };
    });
    await onBeat();
    assert.ok(Math.abs((await gap()).ms) < 3, 'together to begin with');
    let answers = 0;
    for (; answers < 15; answers++) {
      const off = 230 - (await page.evaluate(() => shift));
      if (Math.abs(off) <= 20) break;
      await page.click(off > 0 ? '#speakersfirst' : '#pianofirst');
      await wait(300);
      await onBeat();
    }
    const { ms, top } = await gap(), set = await page.evaluate(() => shift);
    assert.ok(answers < 10 && Math.abs(ms - set) < 3, `${answers} answers, click ${ms} ms, set to ${set}`);
    const slide = (id, to) =>
      page.evaluate(([id, to]) => {
        $(id).value = to;
        for (const type of ['input', 'change']) $(id).dispatchEvent(new Event(type));
      }, [id, to]);
    await slide('level', 0.5);
    await wait(300);
    await onBeat();
    assert.ok(Math.abs((await gap()).top / top - 0.5) < 0.02, 'half as loud');
    await nearEnd(1);
    await wait(2500);
    await onBeat();                                                 // starts again by itself
    await page.click('#together');
    assert.match(await page.textContent('#aligned'), /saved/);
    await page.click('#aligndone');
    assert.equal((await now()).title, title, 'back to the song');
    await page.evaluate(() => { const song = songs.find(s => s.backing); fill(song); play(song); });
    await until(() => playing && current.song.backing && audio.src === live, 'a song with a backing track');
    const loudest = () => page.evaluate(async () => {               // [speakers, piano]
      const x = new Int16Array(await (await fetch(live)).arrayBuffer(), 44), top = [0, 0];
      for (let i = 0; i < x.length; i++) top[i % 2] = Math.max(top[i % 2], Math.abs(x[i]));
      return top;
    });
    assert.equal(await page.evaluate(() => $('backing').hidden), false);
    const half = await loudest(), was = await page.evaluate(() => live);
    await slide('bandlevel', 0.25);                                 // on the player itself
    await page.waitForFunction(was => playing && live !== was && audio.src === live, was);
    const quarter = await loudest();
    assert.ok(Math.abs(quarter[0] / half[0] - 0.5) < 0.03 && Math.abs(quarter[1] / half[1] - 1) < 0.02, `${half} then ${quarter}`);
    assert.equal(await page.textContent('#bandvalue'), '25%');
    await page.evaluate(() => $('alignsong').click());              // and under Line up speakers, while the song plays
    const then = await page.evaluate(() => live);
    const box = await page.locator('#level').boundingBox();         // a real drag
    await page.mouse.move(box.x + 11 + (box.width - 22) * (0.2 / 0.95), box.y + box.height / 2);
    await page.mouse.down();
    await page.mouse.move(box.x + box.width * 0.6, box.y + box.height / 2, { steps: 5 });
    await page.mouse.up();
    await page.waitForFunction(was => playing && live !== was && audio.src === live, then);
    const dragged = await page.evaluate(() => level), louder = await loudest();
    assert.ok(dragged > 0.4 && Math.abs(louder[0] / quarter[0] / (dragged / 0.25) - 1) < 0.05, `${quarter} then ${louder} at ${dragged}`);
    await slide('level', 0.25);
    await page.click('#aligndone');
    const change = async act => {
      await act();
      const was = await page.evaluate(() => live);
      await page.evaluate(() => play(current.song, 0));             // the whole song, to compare
      await page.waitForFunction(was => playing && live !== was && audio.src === live, was);
    };
    const signal = () => page.evaluate(async () => {                // [speakers, turns of the piano's signal: 1 / 22 when idle]
      const x = new Int16Array(await (await fetch(live)).arrayBuffer(), 44);
      let sum = 0, turns = 0;
      for (let i = 0; i < x.length; i += 2) { sum += x[i] * x[i]; if (i && x[i + 1] * x[i - 1] < 0) turns++; }
      return [Math.sqrt(sum / x.length), turns / x.length];
    });
    await change(() => {});
    const mixed = await signal();
    await change(() => slide('loud', 0.4));
    const soft = await signal();
    assert.ok(Math.abs(soft[0] / mixed[0] - 1) < 0.05, `the piano slider leaves the speakers alone: ${mixed} then ${soft}`);
    await change(() => page.evaluate(() => hearOnly('backing')));
    const alone = await signal();
    assert.ok(alone[0] > 0 && Math.abs(alone[1] - 1 / 22) < 0.0005 && soft[1] < 0.04, `the backing alone sends the piano no notes: ${soft} then ${alone}`);
    await change(() => slide('loud', 1));
    await page.evaluate(() => hearOnly('piano'));
    assert.equal(await page.evaluate(() => $('backing').hidden), true, 'no slider without the backing track');
    await page.reload();
    await page.waitForSelector('#home .row');
    assert.deepEqual(await page.evaluate(() => [shift, level]), [set, 0.25]);
    console.log(`     ${answers} answers, speakers ${set} ms later`);
  },
  async offline() {
    await page.click('#home .go:not(.quiet)');
    await playing();
    await until(() => ready && cache.size > 6, 'songs kept ahead');
    await context.setOffline(true);
    for (let i = 0; i < 2; i++) {
      const { title } = await now();
      await nearEnd(3);
      await until(`playing && $('title').textContent !== ${JSON.stringify(title)}`, 'next song without internet');
      await playing();
      await until(() => ready, 'the one after that');
    }
    await page.evaluate(() => audio.pause());                       // a phone call
    await until(() => $('state').textContent === 'Paused', 'paused by the phone');
    await page.evaluate(() => audio.play());
    await until(() => playing && $('state').textContent === 'Playing', 'resumed by the phone');
  },
};

// The virtual piano, and playing after a cold start without internet.
const slide = (id, to) =>
  page.evaluate(([id, to]) => {
    $(id).value = to;
    for (const type of ['input', 'change']) $(id).dispatchEvent(new Event(type));
  }, [id, to]);
const useVirtual = async () => {
  await page.click('#connect');
  await page.click('#outputs [value=virtual]');
  assert.equal(await page.isVisible('#discpane'), false);
  await page.click('#done');
};
// Presses the buttons until only these are heard. 'backing' is the voice and the band where they are apart.
await page.addInitScript(() => {
  window.hearOnly = (...names) => {
    if (current.song.voice) names = names.flatMap(name => (name === 'backing' ? ['voice', 'band'] : [name]));
    const press = on => { for (const b of $('hear').children) if (!b.hidden && names.includes(b.value) === on && audible(current.song).includes(b.value) !== on) b.click(); };
    press(true);
    press(false);
  };
});
const loudness = () => page.evaluate(async () => {                  // of the song in the audio element: [left, right, peak]
  const x = new Int16Array(await (await fetch(live)).arrayBuffer(), 44), sum = [0, 0];
  let top = 0;
  for (let i = 0; i < x.length; i++) { sum[i % 2] += x[i] * x[i]; top = Math.max(top, Math.abs(x[i])); }
  return [...sum.map(s => Math.sqrt((s / x.length) * 2)), top];
});
const remade = was => page.waitForFunction(was => playing && live !== was && audio.src === live, was, { timeout: 20000 });
Object.assign(tests, {
  // A backing with a voice and a band: either can be heard without the other, as loud as with it.
  async parts() {
    const buttons = () => page.evaluate(() => [...$('hear').children].filter(b => !b.hidden).map(b => b.value + (b.ariaPressed === 'true' ? '+' : '')));
    await useVirtual();
    await page.evaluate(() => { const song = songs.find(s => s.voice && s.voice > 0.3 && s.voice < 0.9); fill(song); hear = 'backing'; air = 0; play(song); });
    await until(() => playing && audio.src === live && audio.currentTime > 0.3, 'a voice and a band');
    assert.deepEqual(await buttons(), ['piano', 'voice+', 'band+']);
    const pick = async (...names) => {
      const was = await page.evaluate(() => live);
      await page.evaluate(names => hearOnly(...names), names);
      await remade(was);
      await page.evaluate(() => play(current.song, 0));
      await until(() => !pending && playing && current.from === 0 && audio.src === live, 'from the start');
      const [l, r] = await loudness();
      return l * l + r * r;
    };
    const voice = await pick('voice'), band = await pick('band'), all = await pick('voice', 'band');
    const share = await page.evaluate(() => current.song.voice);
    assert.ok(Math.abs((voice + band) / all - 1) < 0.15, `the two make up the whole: ${voice} + ${band} = ${all}`);
    assert.ok(Math.abs(voice / all - share) < 0.1, `the voice is as loud as with the band: ${voice / all}, ${share}`);
    await pick('piano', 'voice');
    assert.deepEqual(await buttons(), ['piano+', 'voice+', 'band'], 'a singer and a piano, without the band');
    await page.evaluate(() => { for (const name of ['voice', 'piano', 'piano']) document.querySelector(`#hear [value=${name}]`).click(); });
    assert.deepEqual(await buttons(), ['piano+', 'voice', 'band'], 'the last one stays on');
    await pick('piano', 'voice');
    await page.evaluate(() => { const song = songs.find(s => s.backing && !s.voice && s.seconds < 200); fill(song); play(song); });
    await until(() => playing && !current.song.voice && audio.src === live, 'a song without parts');
    assert.deepEqual(await buttons(), ['piano+', 'backing+']);
    assert.ok((await loudness())[0] > 100, 'its backing plays whole');
    await page.reload();
    await page.waitForSelector('#home .row');
    assert.equal(await page.evaluate(() => parts), 'voice', 'remembered');
  },
  async virtual() {
    await useVirtual();
    await page.evaluate(() => { const song = songs.find(s => s.backing && s.seconds < 200); fill(song); play(song); });
    await until(() => playing && audio.src === live && audio.currentTime > 0.3, 'the virtual piano');
    const [left, right, top] = await loudness();
    assert.ok(left > 300 && right > 300 && top < 32700, `both ears, no clipping: ${left} ${right} ${top}`);
    assert.equal(await page.isVisible('#alignsong'), false);
    let was = await page.evaluate(() => live);
    await page.evaluate(() => hearOnly('piano'));                   // the backing track goes, the piano stays, in place
    const before = (await now()).ms;
    await remade(was);
    const after = (await now()).ms;
    assert.ok(after >= before - 300 && after < before + 8000, `carries on: ${before} then ${after}`);
    assert.ok((await loudness())[0] < left, 'without the backing');
    // The two faders move one side each, and either can be heard alone.
    const mix = async change => {
      was = await page.evaluate(() => live);
      await page.evaluate(change);
      await remade(was);
      await page.evaluate(() => play(current.song, 0));               // the whole song, to compare
      await until(() => !pending && playing && current.from === 0 && audio.src === live, 'from the start');
      const [l, r] = await loudness();
      return Math.hypot(l, r);
    };
    const piano = await mix(() => play(current.song, 0));      // only the piano, since above
    const solo = await mix(() => hearOnly('backing'));
    assert.ok(solo > 100 && Math.abs(solo - piano) > 1, `only the backing: ${solo}, only the piano: ${piano}`);
    assert.equal(await page.isVisible('#pianorow'), false);
    const both = await mix(() => hearOnly('piano', 'backing'));
    assert.ok(Math.abs(both / piano - 1) < 0.2, `as loud together as the piano alone: ${both} and ${piano}`);
    const share = await page.evaluate(() => Math.min(0.9, Math.max(0.25, current.song.share)));
    assert.ok(Math.abs((solo / piano) ** 2 - (1 - share)) < 0.2, `balanced as recorded: ${solo} of ${piano}, piano ${share}`);
    await slide('loud', 0.5);
    const softer = await mix(() => hearOnly('backing'));
    assert.ok(Math.abs(softer / solo - 1) < 0.01, 'the piano slider leaves the backing alone');
    const half = await mix(() => hearOnly('piano'));
    assert.ok(Math.abs(half / piano - 0.5) < 0.03, `half the piano: ${piano} then ${half}`);
    // The backing's reverb is its own: it changes the backing, and not the piano alone.
    await page.evaluate(() => { $('air').value = 1; $('air').onchange(); });
    const roomy = await mix(() => hearOnly('backing'));
    assert.ok(roomy / solo > 1.1, `reverb on the backing: ${solo} then ${roomy}`);
    const dry = await mix(() => { $('air').value = 0; $('air').onchange(); });
    assert.ok(dry < roomy && Math.abs(dry / solo - 1) < 0.05, `and off: ${dry}`);
    assert.equal(await page.textContent('#airvalue'), 'Off');
    await mix(() => hearOnly('piano'));
    assert.equal(await page.isVisible('#airrow'), false, 'no slider without the backing');
    await slide('loud', 1);
    was = await page.evaluate(() => live);
    await slide('wet', 0.8);
    await remade(was);
    await toggle();
    const { ms } = await now();
    assert.equal((await now()).sound, 'none');
    await toggle();
    await until(() => playing && audio.src === live && audio.currentTime > 0.1, 'resumed');
    assert.ok(Math.abs((await now()).ms - ms) < 1500, 'from the same place');
    await until(() => ready, 'the next song prepared');
    const { title } = await now();
    await nearEnd(2);
    await until(`playing && $('title').textContent !== ${JSON.stringify(title)}`, 'the next song by itself');
    assert.equal((await now()).ends, 0);
    await page.click('#connect');                                   // back to the piano: the music stops
    await page.click('#outputs [value=disc]');
    await page.click('#done');
    assert.equal((await now()).button, 'Play');
    await toggle();
    await playing();
    assert.equal(await page.evaluate(() => current.lead), 1.3);
    await page.reload();
    await page.waitForSelector('#home .row');
    assert.deepEqual(await page.evaluate(() => [output, wet, hear]), ['disc', 0.8, 'piano']);
  },
  async tone() {                                                    // felt to bright: only the color changes, not the loudness
    await useVirtual();
    const heard = await page.evaluate(async () => {
      const db = x => 10 * Math.log10(x), all = [];
      for (const song of [songs.find(s => /Clair de/.test(s.title) && /Debussy/.test(s.composer)), songs.find(s => s.title === 'Honky Tonk Train Blues')]) {
        const events = (await eventsFor(song)).slice(0, 900), row = [];
        for (const timbre of [-1, -0.5, 0, 0.5, 1]) {
          const make = async events => new Int16Array(await (await VirtualPiano.render({ events, timbre }, { key: String(Math.random()), rush: true })).arrayBuffer());
          const x = await make(events), y = await make([events[0] + 1300, ...events.slice(1)]);
          const again = await make(events);
          if (!x.every((v, i) => v === again[i])) throw Error('the same song came out differently');
          let sum = 0, change = 0, top = 0, seam = 0;                 // `change` is what is above 2 kHz
          const low = [0, 0, 0, 0], k = 1 - Math.exp((-2 * Math.PI * 2000) / 44100);
          for (let i = 2; i < x.length - 200000; i++) {
            sum += x[i] ** 2; const c = i % 2; low[c] += k * (x[i] - low[c]); const h = x[i] - low[c]; low[2 + c] += k * (h - low[2 + c]); change += (h - low[2 + c]) ** 2; top = Math.max(top, Math.abs(x[i]));
            seam = Math.max(seam, Math.abs(x[i] - y[i + 57330 * 2]));
          }
          row.push({ loud: db(sum / x.length / 32768 ** 2), bright: db(change / sum), top, seam });
        }
        all.push(row);
      }
      return all;
    });
    for (const row of heard) {
      console.log('     ' + row.map(r => `${r.loud.toFixed(1)}/${r.bright.toFixed(1)}/${r.top}/${r.seam}`).join('  '), '(loudness, brightness, peak, seam)');
      row.forEach((r, i) => {
        assert.ok(!i || r.bright > row[i - 1].bright + 0.5, 'each step is brighter');
        assert.ok(Math.abs(r.loud - row[2].loud) < 2, 'as loud as before');
        assert.ok(r.seam < r.top * 0.04, 'no seams');
      });
    }
    await page.evaluate(() => { const song = songs.find(s => !s.backing && s.seconds < 200); fill(song); play(song); });
    await until(() => playing && audio.src === live && audio.currentTime > 0.1, 'the song');
    const was = await page.evaluate(() => live);
    await slide('timbre', -1);
    await remade(was);
    await page.reload();
    await page.waitForSelector('#home .row');
    assert.equal(await page.evaluate(() => timbre), -1);
  },
  async rhodes() {                                                  // the electric piano: in time, louder when played harder, swaying
    const found = await page.evaluate(async () => {
      const make = async (events, more) => new Int16Array(await (await VirtualPiano.render({ events, instrument: 'rhodes', ...more }, { key: String(Math.random()), rush: true })).arrayBuffer());
      const rms = (x, c = 0) => { let sum = 0; for (let i = c; i < 176400; i += 2) sum += x[i] ** 2; return 10 * Math.log10(sum / 88200 / 32768 ** 2); };
      const starts = [], steps = [], tune = [];
      for (const key of [30, 45, 60, 73, 88]) {
        const x = await make([1000, key, 80, 700, key, 0]);
        let top = 0, i = 0;
        for (const v of x) top = Math.max(top, Math.abs(v));
        while (Math.abs(x[i]) < top / 10) i++;
        starts.push(i / 88.2 - 1000);
        const at = f => { let a = 0, b = 0; for (let n = 48000; n < 70000; n++) { const w = 0.5 - 0.5 * Math.cos((2 * Math.PI * (n - 48000)) / 22000), t = (2 * Math.PI * f * n) / 44100; a += w * x[2 * n] * Math.cos(t); b += w * x[2 * n] * Math.sin(t); } return a * a + b * b; };
        let best = 0, cents = 0;
        for (let c = -60; c <= 60; c += 2) { const e = at(440 * 2 ** ((key - 69) / 12 + c / 1200)); if (e > best) { best = e; cents = c; } }
        tune.push(cents);
      }
      for (const key of [40, 60, 81]) steps.push(await Promise.all([20, 35, 50, 65, 80, 95, 110, 125].map(async v => +rms(await make([0, key, v, 1500, key, 0])).toFixed(1))));
      const chord = [0, 48, 80, 0, 60, 80, 0, 64, 80, 3000, 48, 0, 0, 60, 0, 0, 64, 0], still = await make(chord), moving = await make(chord, { sway: 1 });
      const side = x => { let most = 0; for (let t = 0; t < 40; t++) { let l = 0, r = 0; for (let i = t * 4410; i < (t + 1) * 4410; i += 2) { l += x[i] ** 2; r += x[i + 1] ** 2; } most = Math.max(most, Math.abs(10 * Math.log10(l / r))); } return most; };
      const song = songs.find(s => /Clair de/.test(s.title) && /Debussy/.test(s.composer)), events = (await eventsFor(song)).slice(0, 1500);
      const loud = async instrument => { const x = await make(events, { instrument }); let sum = 0, top = 0; for (const v of x) { sum += v * v; top = Math.max(top, Math.abs(v)); } return [10 * Math.log10(sum / x.length / 32768 ** 2), top]; };
      return { starts, tune, steps, still: side(still), moving: side(moving), grand: await loud('piano'), rhodes: await loud('rhodes') };
    });
    console.log('     ' + JSON.stringify(found, (k, v) => (typeof v === 'number' ? +v.toFixed(1) : v)));
    assert.ok(found.starts.every(ms => Math.abs(ms) < 8), 'in time');
    assert.ok(found.tune.every(c => Math.abs(c) <= 12), 'in tune');
    for (const row of found.steps) row.forEach((level, i) => assert.ok(!i || level > row[i - 1], 'harder is louder'));
    assert.ok(found.moving > found.still + 4, 'sways');
    assert.ok(Math.abs(found.grand[0] - found.rhodes[0]) < 3, 'about as loud as the grand');
    await useVirtual();
    await page.evaluate(() => { const song = songs.find(s => !s.backing && s.seconds < 200); fill(song); play(song); });
    await until(() => playing && audio.src === live && audio.currentTime > 0.3, 'the grand');
    const was = await page.evaluate(() => live);
    await page.click('#connect');
    await page.click('#instruments [value=rhodes]');                // while it plays
    assert.ok(await page.isVisible('#sway'));
    await remade(was);
    if (process.env.SHOT) await page.screenshot({ path: process.env.SHOT });
    await page.click('#done');
    await page.reload();
    await page.waitForSelector('#home .row');
    assert.equal(await page.evaluate(() => instrument), 'rhodes');
  },
  async seek() {
    await useVirtual();
    await page.evaluate(() => { const song = songs.find(s => !s.backing && s.seconds > 150 && s.seconds < 200); fill(song); play(song); });
    await until(() => playing && audio.src === live && audio.currentTime > 0.1, 'the song');
    const jump = await page.evaluate(async () => {
      const t = performance.now();
      $('seek').value = 100;
      for (const type of ['input', 'change']) $('seek').dispatchEvent(new Event(type));
      const was = live;
      while (live === was) await new Promise(ok => setTimeout(ok, 5));
      return performance.now() - t;
    });
    assert.ok(jump < 500, `seeks at once: ${jump} ms`);
    await wait(500);
    assert.ok(Math.abs((await now()).ms - 100500) < 1200);
    const was = await page.evaluate(() => live);
    await slide('speed', 0.5);
    await remade(was);
    await until(() => audio.duration > 0, 'its length');
    const { long, song, from } = await page.evaluate(() => ({ long: audio.duration, song: current.song.seconds, from: current.from / 1000 }));
    assert.ok(from > 99 && long > (song - from) / 0.5, `${long} s left of ${song} from ${from}`);
  },
  async downloads() {
    await page.waitForFunction(() => navigator.serviceWorker.controller, null, { timeout: 8000 });
    await until(async () => (await (await caches.open('shell')).keys()).length >= 17, 'the site saved');
    await page.click('#connect');
    await page.click('#outputs [value=virtual]');
    for (const kind of ['rhodes', 'piano']) {
      await page.click(`#instruments [value=${kind}]`);
      await page.click('#pack');
      await page.waitForFunction(kind => packKept(kind), kind, { timeout: 20000 });
      assert.match(await page.textContent('#packstate'), /without internet/);
    }
    await page.click('#done');
    const name = await page.evaluate(() => {                        // the shortest playlist with a backing track, and no very long pieces
      const size = n => songsIn({ id: 'list:' + n }).length;
      return playlists().map(([n]) => n).filter(n => { const all = songsIn({ id: 'list:' + n }); return all.some(s => s.backing) && all.every(s => s.seconds < 420); }).sort((a, b) => size(a) - size(b))[0];
    });
    page.on('dialog', dialog => dialog.accept());
    await page.evaluate(name => go('list:' + name), name);
    const size = (await now()).songs;
    await page.click('#keep');
    await page.waitForFunction(() => !fetching && /Downloaded/.test($('kept').textContent), null, { timeout: 30000 });
    assert.equal(await page.locator('#list .keep[data-state=yes]').count(), size);
    await page.evaluate(() => go('mood:calm'));                     // and one song by itself
    const single = await page.evaluate(() => [...$('list').children].findIndex(li => li.querySelector('.keep').dataset.state === 'no'));
    await page.locator('#list .keep').nth(single).click();
    await until(() => !fetching && songs.filter(s => wanted.has(s.id)).every(kept), 'one song');
    await page.evaluate(() => (location.hash = ''));

    await goOffline();
    await page.goto(url + '/', { waitUntil: 'load' });              // a cold start, as from the home screen
    await page.waitForSelector('#home .row');
    await until(() => !$('play').disabled, 'the songs without internet');
    await page.click('#home .row:has-text("Downloaded") .go');
    assert.equal(await page.evaluate(() => queue.length), size + 1);
    const plays = async what => {
      const song = await page.evaluate(() => { const song = queue.find(s => s.backing); play(song); return song.title; });
      await page.waitForFunction(title => playing && !pending && current.song.title === title && audio.src === live && audio.currentTime > 0.2, song, { timeout: 20000 });
      const sound = await loudness();
      assert.ok(sound[0] > 100 && sound[1] > 100, `${what} without internet: ${sound}`);
      await page.waitForFunction(() => ready, null, { timeout: 20000 });
    };
    await plays('the virtual piano');
    await page.evaluate(() => { $('instruments').children[1].click(); pause(); });
    await plays('the electric piano');
    await page.evaluate(() => setOutput('disc'));
    await plays('PianoDisc');
    await page.evaluate(() => go('all'));
    assert.ok((await page.locator('#list .away').count()) > 1000, 'the others are dimmed');
    await page.evaluate(() => { setOutput('virtual'); go('downloaded'); });
    await page.click('#keep');                                      // remove them all again
    await until(() => ![...stored.keys()].some(p => p.startsWith('/songs/')), 'removed');
  },
});
const goOffline = async () => {
  if (process.env.SERVER) process.kill(Number(process.env.SERVER));  // the surest way: the site is gone
  else await context.setOffline(true);
};

try {
  await page.goto(url);
  await page.fill('#p', process.env.SITE_PASSWORD ?? 'test-pass');
  await page.click('button');
  await page.waitForSelector('#home .row');
  await until(() => !$('play').disabled && songs.length, 'songs loaded');
  await tests[test]();
  assert.equal((await now()).wide, 0, 'nothing sticks out sideways');
  assert.deepEqual(errors, []);
  console.log('ok  ', test, screen);
} catch (error) {
  console.log('FAIL', test, screen, error.message.slice(0, 600), errors);
  process.exitCode = 1;
} finally {
  await browser.close();
}
