# Piano radio

A small web player for the MIDI library. The browser turns each song into the PianoDisc signal, so the site
stores only note data and some backing tracks, no piano audio. Connect the phone to the piano's Bluetooth receiver and press play.

    uv run --no-sync python web/build.py            # export the library to web/public/songs (not in Git)
    cd web && npm i && npx vercel env pull          # once, for the backing track storage
    cd web && SITE_PASSWORD=test node dev.mjs       # local preview at http://localhost:4173
    cd web && npx vercel deploy --prod              # publish

To add music: add pieces to the library (docs/LIBRARY.md), run `build.py`, deploy. To leave a song off the
site, put its id in `exclude.txt`.

## Code

| File in `public/` | Holds |
| --- | --- |
| `encoder.js` | Song to PianoDisc signal, run in workers |
| `state.js` | Settings, the catalog, and the collections songs are grouped into |
| `player.js` | Getting songs ready, playing, pausing, and the queue |
| `screen.js` | The player on screen, the keyboard, and the lock screen |
| `browse.js` | Home, artists, and the songs of a collection |
| `app.js` | Controls and starting up |

They are plain scripts that share one scope and load in that order; there is no build step. Format with
`npx prettier@3 --print-width 120 --single-quote --arrow-parens avoid --write public/*.js public/style.css`.

Browser tests, with the local preview running (`cd test && npm i` once):

    for t in browse play taps radio offline; do node test/site.mjs $t mini; done      # also: se, chrome

## How it behaves

- **Private:** `middleware.js` puts every file behind one password, `SITE_PASSWORD` in the Vercel project. Most
  songs are transcriptions of commercial recordings, so keep the site for family.
- **Signal:** `public/encoder.js` ports `piano_player/pianodisc.py`. Run `web/test/check_signal.py 0 1` after changing it.
- **Pausing, skipping and seeking** first send key and pedal releases, so nothing stays held down on the piano.
- **Softer / Louder** changes strike velocity. The phone's own volume sets the signal level and should stay put.
- **Browsing:** the address after `#` is the screen: empty for home, `artists`, or a collection such as `genre:jazz`,
  `list:<playlist>`, `artist:<name>`, `mood:calm`, `loved` or `all`. Mood and order filter inside a collection. Browsing
  never changes the queue; a play button or a song sets `source`, which the queue is filled from.
- **Spotify links:** `library/spotify.json` holds each playlist’s Spotify id and its track ids by position.
- **Playing in the background:** a locked phone suspends a page whose audio has ended. `advance()` in `public/player.js`
  swaps in the next song, already encoded, during the last half second of the current one, so the audio never ends.
  If the next song isn't ready, an idle signal repeats until it is.
- **Accompaniment:** songs that aren't piano alone have an `.m4a` of everything but the piano (`library/accompaniment/`,
  listed in `accompaniment.json`). `build.py` packs it into 20-second parts, because Safari decodes long files very slowly. The browser puts it on the left channel. **Backing track** in the player turns it off,
  and the slider under "Connect the piano" moves the speakers earlier or later. Use plain AAC: HE-AAC decodes 46-68 ms late.
- **Backing track storage:** packed tracks (`web/backing/`) live in a private Vercel Blob store, `piano-backing`, because a
  free deployment may not pass 100 MB. `build.py` runs `upload.mjs`, which sends new and changed ones and notes them in
  `backing/uploaded.json`. `api/band.js` checks the password cookie and sends the file. Free each month: 1 GB stored, 10 GB
  downloaded (about 5,000 plays), 2,000 uploads. Going over costs nothing but locks the store for 30 days; songs then
  play piano only. `LIMIT` in `build.py` stops at 900 MB and leaves the newest tracks off.
- **Playlists:** `library/playlists.json` holds `{name: {piece id: position}}`. Each one gets its own button.
