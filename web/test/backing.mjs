// Saves the exact audio the site makes for a song:  node test/backing.mjs "luminary" out.wav    (SITE, SITE_PASSWORD)
import { writeFileSync } from 'node:fs';
import { webkit, devices } from 'playwright-core';

const [query, target] = process.argv.slice(2);
const browser = await webkit.launch();
const page = await (await browser.newContext(devices['iPhone 13 Mini'])).newPage();
await page.addInitScript(() => {
  localStorage.opened = 'true';
  const play = HTMLMediaElement.prototype.play;
  HTMLMediaElement.prototype.play = function () { this.muted = true; return play.call(this); };
});
await page.goto(process.env.SITE ?? 'http://localhost:4173');
await page.fill('#p', process.env.SITE_PASSWORD ?? 'test-pass');
await page.click('button');
await page.waitForSelector('#home .row');
await page.fill('#search', query);
await page.click('#list .song');
await page.waitForFunction(() => playing, null, { timeout: 30000 });
console.log(await page.evaluate(() => [current.song.title, 'backing:', !!current.song.backing, 'button shown:', !$('band').hidden].join(' ')));
const audio = await page.evaluate(async () => {
  const bytes = new Uint8Array(await (await fetch(live)).arrayBuffer());
  let text = '';
  for (let i = 0; i < bytes.length; i += 32768) text += String.fromCharCode(...bytes.subarray(i, i + 32768));
  return btoa(text);
});
writeFileSync(target, Buffer.from(audio, 'base64'));
await browser.close();
