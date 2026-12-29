---
name: add-music
description: Add songs to the Piano Player library as playable piano tracks. Use when the user gives a YouTube video or playlist, a Spotify link, audio or MIDI files, or describes songs they want ("ten Chopin waltzes", "more songs like these").
---

# Add music

Turn the request into a **song list** in `library/jobs/`, drop what the library already has, and let the M1 Max convert the rest.
Scripts, queueing and YouTube limits are described in `transcribe/README.md`. Run commands from the repository root.

## 1. List the songs

| The user gives | Do |
| --- | --- |
| YouTube video or playlist | `python3 transcribe/youtube.py URL library/jobs/NAME.json`. A video with chapters becomes one song per chapter. If the chapters are missing but the printed description or the comments have times, add `video`, `start` and `end` by hand, with `id` as `VIDEO_START-END`. |
| Spotify playlist | `uvx --from spotdl python transcribe/playlist.py URL library/playlists/NAME.json` |
| Spotify album, artist or track | Write the same `{name, tracks: [{id, title, artist, seconds, album}]}` file from the link's page. |
| A description | Choose the songs yourself, guided by the user's taste in memory and `library/curated.json`. Write `library/wanted/NAME.txt`, a line each: `title \| composer \| hint`. |
| Audio or MIDI files | `uv run python -m piano_player.library add` after step 2. Steps 3 and 4 don't apply. |

Correct every title and composer: the piece's usual name, and who wrote it. Who plays or sings goes in `performer`, on every song, with commas between
several people. `youtube.py` guesses the channel, so correct it where the channel only posts other people's recordings. Spotify credits classical
music as `composer, player`: split those. If a YouTube list
comes out swapped, delete it and run `youtube.py` again with `composer-first` at the end. Compare each length with the real piece: a chapter of a few seconds is a mistake in the
video's track list, so leave it out and tell the user.

Add `"solo": true` when a named pianist plays alone, such as classical recordings: it is faster, and applause can't become a backing track.

Done when every requested song is on the list with a correct name, or on your list of ones left out and why.

## 2. Drop duplicates

`python3 transcribe/known.py LIST` prints candidates from the library and from lists not yet converted. Judge each one. It is a duplicate
when it is the same composition for piano, whoever plays it. A different piece with a similar name is not, and neither is a clearly
different arrangement when the user asked for that version. Also search `library/manifest.json` for other names a piece goes by
(opus numbers, nicknames, translations). Delete duplicates from the list, noting each with the library song it matches.

Done when every song on the list has been judged.

## 3. Find recordings

Song lists made by `youtube.py` have them already. Otherwise:

- Playlist: `python3 transcribe/match.py library/playlists/NAME.json library/jobs/NAME.json`
- Wanted list: `python3 transcribe/find.py library/wanted/NAME.txt .local/transcribe/NAME.found.json`, then write
  `library/jobs/NAME.json` with your pick for each: `id`, `title`, `composer`, `performer`, and `genre` when it is not modern.

Prefer solo piano, unless the user asked for a song with its band. Take Rousseau's recording when there is one: the user finds them
clean and very nice to listen to. Between others, prefer clean, unhurried studio recordings to live ones.

## 4. Convert

1. Put the list first in `library/jobs/lists.json`, marked `split`.
2. `zsh transcribe/deploy.sh`
3. Start it, unless `pgrep -f worker.py` on the M1 Max shows it running:
   `ssh m1max 'cd piano-library && (nohup zsh run.sh > /dev/null 2>&1 < /dev/null &)'`
   A run already going picks up new lists by itself, but needs a restart to use changed scripts.
4. Wait in the background until every id on the list has a file in `meta/` or `bad/` there. `work.log` and `split.log` show progress.

A song is solo, has a backing track, or has no piano. A singer with only a piano is recognized and split by a vocal model; if the user wants
just those, drop songs whose `sampled` in `meta/ID.json` is over 5% bass, drums, guitar and other together. When the user wanted solo piano and `split.log` says otherwise, find another recording.

## 5. Add to the library

1. `PYTHONPATH=. uv run --no-sync python transcribe/collect.py` adds them, for the Mac app. `+` marks new songs, followed by any warnings.
2. Give a video with chapters its own playlist in `library/curated.json`, in the video's order and with the duplicates' existing
   library ids. Do the same for other requests when the user wants a playlist. Then collect again.
3. `uv run --no-sync python web/build.py` prepares the website.
4. Publishing the website is `cd web && npx vercel deploy --prod`. Do it when the user asks for it. `transcribe/sync.sh` does steps 1, 3
   and 4 every ten minutes, so it suits big batches the user wants published.

To take a library song from another recording, run `PYTHONPATH=. uv run --no-sync python transcribe/swap.py LIBRARY_ID VIDEO_ID PERFORMER`,
then steps 4 and 5. It keeps its id, favorites and playlists. Publish only after its new notes are collected.

Done when every id on the list is the `source` of a library song, or is reported as failed. Songs need no listening check one by one.

Tell the user what was added, what was already there (and as what), and what was left out and why.
