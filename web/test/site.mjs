// Drives the real site in a browser, muted. Start `SITE_PASSWORD=test-pass node dev.mjs` first, then:
//   node test/site.mjs browse|play|taps|radio|offline  mini|se|chrome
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
const browser = phone ? await webkit.launch() : await chromium.launch({ channel: 'chrome', args: ['--mute-audio'] });
const context = await browser.newContext(screens[screen]);
await context.addInitScript(() => {
  localStorage.opened = 'true';
  const play = HTMLMediaElement.prototype.play;
  HTMLMediaElement.prototype.play = function () {
    this.muted = true;
    return play.call(this);
  };
  window.ends = 0;
  document.addEventListener('ended', () => window.ends++, true);
});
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

    await page.fill('#search', 'chopin');
    const found = await now();
    assert.ok(found.songs > 0);
    await page.locator('#rows .open').first().click();
    await page.goBack();
    await wait(200);
    assert.equal(await page.inputValue('#search'), 'chopin');
    assert.equal((await now()).queue, calm.songs, 'looking around leaves the queue alone');
    await page.fill('#search', 'zzz');
    assert.match(await page.textContent('#note'), /Nothing matches/);
    await page.fill('#search', '');

    await page.click('#home .tiles button >> nth=0');
    await page.locator('#list .heart').first().click();
    await page.reload();
    await page.waitForSelector('#list li');
    await back();
    assert.match(await page.textContent('#home .row >> nth=1'), /1 song$/);
    await page.click('#home .go >> nth=1');                         // plays favorites in one tap
    await playing();
    assert.equal((await now()).queue, 1);
    await page.goto(url + '/#genre%3Anope');
    await page.reload();
    await page.waitForSelector('#home .row');
    assert.equal((await now()).view, '');
  },
  async play() {
    await page.click('#home .go');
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
    await page.click('#home .go');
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
    await page.click('#home .go');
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
  async offline() {
    await page.click('#home .go');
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
