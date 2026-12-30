# Piano radio

A small web player for the MIDI library. The browser turns each song into the PianoDisc signal, or plays it on a
sampled grand piano for headphones and speakers (**Virtual piano**). The site stores note data, some backing tracks and the
piano's samples, but no recordings of songs. Both work without internet once downloaded.

    uv run --no-sync python web/build.py            # export the library to web/public/songs (not in Git)
    uv run --no-sync python web/piano.py            # once: the virtual piano's samples, web/public/piano and rhodes (not in Git)
    cd web && npm i && npx vercel env pull          # once, for the backing track storage
    cd web && SITE_PASSWORD=test node dev.mjs       # local preview at http://localhost:4173
    git config core.hooksPath scripts/git-hooks     # once: pushing to main also publishes the site
    cd web && npx vercel deploy --prod              # publish without a push, such as after adding songs

Pushing to main publishes from this Mac first, and pushes only if that worked (`scripts/git-hooks/pre-push`). It uploads the
files as they are on disk, uncommitted changes included. `git push --no-verify` skips it.

To add music: add pieces to the library (docs/LIBRARY.md), run `build.py`, deploy. To leave a song off the
site, put its id in `exclude.txt`.

## Code

| File in `public/` | Holds |
| --- | --- |
| `encoder.js` | Song to PianoDisc signal, run in workers |
| `links.js` | Reading and writing the address of a view |
| `state.js` | Settings, the catalog, and the collections songs are grouped into |
| `offline.js` | Downloads: songs and the virtual piano's samples |
| `virtual.js` | Song to audio on the virtual piano: which sample sounds when |
| `player.js` | Getting songs ready, playing, pausing, and the queue |
| `screen.js` | The player on screen, the keyboard, and the lock screen |
| `browse.js` | Home, artists, and the songs of a collection |
| `about.js` | A song's details, opened in steps |
| `align.js` | Lining up the speakers with the piano |
| `add.js` | "Add songs from YouTube", which talks to `transcribe/adder.py` |
| `favorites.js` | Favorites, and keeping them in the account of whoever signed in |
| `app.js` | Controls and starting up |
| `sw.js` | The service worker: opens the site without internet |
| `mixer.js` | Adds up the virtual piano's notes, reverb and backing, in a worker |

They are plain scripts that share one scope and load in that order; there is no build step. A name defined in two of them silently
replaces the first, so `npm test` checks for that.

On the server, `access.js` decides who may enter, `middleware.js` asks it for every file, and `database.js` opens Turso.

Checks use [Vite+](https://viteplus.dev/guide/), set up in `vite.config.ts`: `npm run check` (format and lint), `npm run format`, and
`npm test` (the virtual piano's reverb, links, codes and favorites).

Browser tests, with the local preview running (`cd test && npm i` once):

    for t in people browse about links play taps radio queue align offline parts virtual seek tone rhodes downloads; do node test/site.mjs $t mini; done      # also: se, chrome

`downloads` proves the offline part by stopping the server: start `dev.mjs` yourself and pass its process id as `SERVER`.
`WEBKIT` can name another WebKit build to run.

`favorites` needs two people without favorites, named Ann and Bob, in the preview's own database, and their codes in `CODES=ann=…,bob=…`.
`dev.mjs` says how to add them.

## How it behaves

- **Private:** `middleware.js` puts every file behind a person's own code. `SITE_PASSWORD` in the Vercel project signs the cookies; it was once the family's password. Most
  songs are transcriptions of commercial recordings, so keep the site for family.
- **People:** `node people.mjs add "Name"` makes someone a code, `node people.mjs` lists everyone, and `rename` and `remove` do what they say. It needs
  `TURSO_DATABASE_URL` in `.env.local` (`npx vercel env pull`) and `TURSO_AUTH_TOKEN` in `.env.turso`, because Vercel keeps the token secret. Codes are written to `.local/people.txt`; the database has only
  hashes. Adding someone again gives a new code and signs out their devices. Removing takes up to a minute. No deploy is needed for any of it.
  Changing `SITE_PASSWORD` signs everyone out, but codes stay the same.
- **Favorites:** kept in `loved` on the device, and in Turso for the person signed in. Changes wait in `account.changes` until there is internet.
  Hearts from before signing in join the account; those of someone else who was signed in on the device don't. If Turso is away, the music still plays.
- **Signal:** `public/encoder.js` ports `piano_player/pianodisc.py`. Run `web/test/check_signal.py 0 1` after changing it.
- **Pausing, skipping and seeking** first send key and pedal releases, so nothing stays held down on the piano.
- **Piano and Backing** are two separate sliders; the phone or Mac sets the overall volume. A button turns each part on or off
  (`audible()`): **Piano** and **Backing**, or **Piano**, **Voice** and **Band** for songs that have both apart (`voice` in the catalog: the voice's share
  of the backing, from `library/voices.json`). The last one on stays on. `hear` and `parts` hold the choice. With its reverb off, the backing alone is the
  raw track. A solo backing isn't remembered after a reload, and songs without a backing always play the piano. `level` is also in Line up the speakers.
  One `.band` file holds the voice and the band, and only the ones wanted are decoded. Each is as loud as in the whole.
- **Balance on the virtual piano:** `share`, the piano's part of the sound in the recording, comes from the stems (`library/balance.json`). `balance()` in `virtual.js` measures
  the notes and the backing and matches it, within 25 to 90% piano, as loud together as the piano alone. The backing has its own reverb slider (`air`), in the same room as
  the piano's (`wet`). It starts low, because the recording has a room already. PianoDisc has no such balance: there the speakers' volume sets it.
- **Speed** (50 to 200%; from 300% the busiest songs arrive over 0.1 s late) respaces the notes inside the signal; the audio's own playback rate must stay at 1 or the piano can't read
  it. At another speed the backing track is left out. Positions are always in song time, as played.
  It stays for the next songs and goes back to normal on reload.
- **Virtual piano:** `virtual.js` and `mixer.js` render the whole song to a WAV for the same audio element the PianoDisc signal
  uses, so the queue, seeking, the lock screen and background playing are shared. Playing live from Web Audio would stop when a
  phone locks. The mixing is plain arithmetic, not Web Audio or Tone.js: Safari's sample players drop 128 samples and play on
  late when another thread touches them, which spoiled about 1 render in 12. A song takes about 1% of its length to render on a Mac (WebKit), and the next one is always ready ahead.
  Seeking and resuming cut the finished audio, so they are instant; reverb, speed, loudness or backing changes render again while
  the music plays on. Samples: 8 velocity layers, every third key, loudness blended between layers, release resonance,
  key and pedal noise, and no dampers above E6. **Felt / Bright** (`timbre`, -1 to 1) picks a softer or harder recording at the
  same loudness, and a shelf filter, attack and key noise add to it; 0 is the piano as recorded.
- **Electric piano:** `instrument` is `piano` or `rhodes`, each a folder of samples with its own download. The Rhodes is jRhodes3d (CC BY 4.0).
  Its recordings are all about equally loud, so `piano.py` gives the layers their dynamics. Tremolo (`sway`) moves it from side to side.
  Both packs are 56 MB of the 100 MB a free deployment may hold; credits show in the dialog and must stay. The backing's volume is saved apart from the one for the piano (`mix`, `level`).
- **Without internet:** `sw.js` keeps the site and catalog (add new files to its `SHELL`); it always prefers the internet, so a
  deploy shows at once. `offline.js` keeps `.notes`, `.band` and piano samples in the `downloads` cache. `wanted` is what
  the listener asked for, `stored` what is here. Both addresses carry a version (`?v=`), so a changed song is fetched again on
  the next visit. Songs that aren't on the phone are dimmed and passed over. A Home Screen app and Safari don't share downloads.
- **The Piano slider** changes strike velocity on PianoDisc, never the pedal, and plain volume on the virtual piano. For PianoDisc the phone's own volume sets the signal level and should stay put.
- **Browsing:** the address after `#` is the screen: empty for home, `artists`, `performers`, or a collection such as `genre:jazz`,
  `list:<playlist>`, `artist:<name>`, `performer:<name>`, `mood:calm`, `with:Voice` (or `Bass`, `Drums`, `Backing`), `loved`, `captured`, `backed`, `pasted` (came through *Add songs from YouTube*), `downloaded` or `all`, or one song, `song:<id>`. Browsing
  never changes the queue; a play button or a song sets `source`, which the queue is filled from.
- **Links:** search, mood and order follow a `?`, as in `#genre:jazz?q=blue&mood=calm&sort=short` (`sort` is `title`, `artist`, `new`, `old`, `short` or
  `long`). They change the address in place; moving to another view adds to the history. The open player on a phone has the address of
  the song that is on, and its title, artist and "Up next from" lead to their views. A link never starts or stops music. Names match without
  accents or capitals, and one that is gone opens home and says so. The code page passes the link on. It all stays after the `#`, so
  opening a link doesn't reload the page. `loved` and `downloaded` show those of whoever opens them; settings are not in links.
- **Only real pianists:** the switch on home hides songs credited to Piano Player, everywhere. `offered()` is the list to show;
  `songs` stays complete, so downloads of hidden songs are kept.
- **Queue:** `waiting` holds the songs someone queued. `place()` keeps them right after the current song in `queue`, which never
  holds a song twice. They outlast picking another song, but not reloading the page.
- **Sharing:** *Share song* gives `/song/<id>`, which `middleware.js` answers. For someone signed in it leads to the song's view. Without it,
  it is the code page with the song's title, artist, performer and YouTube picture in its Open Graph tags, for the preview in Messages. Nothing
  else shows without a code. An iPhone opens links in Safari, never in the app on the Home Screen, so a link pasted into the app's search
  opens there instead.
- **Artist and performer:** `composer` is who a song is known by or who wrote it, `performer` who plays or sings on the recording. Several names
  are separated by commas, and each has its own view. The performer is shown where it differs from the artist.
- **YouTube links:** `build.py` takes the video id from a song's `source` in the library: the recording it was converted from.
- **Spotify links:** `library/spotify.json` holds each playlist’s Spotify id and its track ids by position.
- **Playing in the background:** a locked phone suspends a page whose audio has ended. `advance()` in `public/player.js`
  swaps in the next song, already encoded, during the last half second of the current one, so the audio never ends.
  If the next song isn't ready, an idle signal repeats until it is.
- **Accompaniment:** songs that aren't piano alone have an `.m4a` of everything but the piano (`library/accompaniment/`,
  listed in `accompaniment.json`). `build.py` packs it into 20-second parts, because Safari decodes long files very slowly. It is stereo, at 80 kbps; 128 adds little below 16 kHz and would not fit the free storage.
  For PianoDisc the browser makes it mono, on the left channel. **Line up the speakers** (in the player and under "Connect piano") plays a note and a click together and asks which came first, then saves the delay (`shift`) and speaker volume (`level`) on that phone. Use plain AAC: HE-AAC decodes 46-68 ms late.
- **Backing track storage:** packed tracks (`web/backing/`) live in a private Vercel Blob store, `piano-backing`, because a
  free deployment may not pass 100 MB. `build.py` runs `upload.mjs`, which sends new and changed ones and notes them in
  `backing/uploaded.json`. `api/band.js` checks the cookie and sends the file. Free each month: 1 GB stored, 10 GB
  downloaded (about 5,000 plays), 2,000 uploads. Going over costs nothing but locks the store for 30 days; songs then
  play piano only. `LIMIT` in `build.py` stops at 900 MB and leaves the newest tracks off.
- **Hand-picked playlists:** `library/curated.json` holds `{name: {about, songs: {piece id: note}}}`, in order. They come first on the
  home page, and the notes show under the songs. Run `transcribe/collect.py` and `build.py` after changing it.
- **Playlists:** `library/playlists.json` holds `{name: {piece id: position}}`. Each one gets its own button.
