# Turning recordings into piano MIDI

A song goes: playlist → YouTube recording → M1 Max downloads and converts it → library → website and Mac app.

| Where | Script | What it does |
| --- | --- | --- |
| MacBook | `playlist.py` | Saves a Spotify playlist's tracks to `library/playlists/` |
| MacBook | `youtube.py` | Makes a song list from a YouTube link, one song per chapter or playlist entry |
| MacBook | `known.py` | Shows what the library may already have of a list |
| MacBook | `swap.py` | Takes a library song from another recording, keeping its id |
| MacBook | `match.py` | Finds a recording of each track and writes a song list to `library/jobs/` |
| MacBook | `find.py` | Without a playlist: searches for solo piano recordings of a hand-written list in `library/wanted/` |
| MacBook | `deploy.sh` | Copies scripts and lists to the M1 Max |
| M1 Max | `run.sh` | Runs everything below until it is done |
| M1 Max | `worker.py` | Downloads, and converts with Transkun (`model.py`) |
| M1 Max | `split.py` | For lists marked `split`: separates the piano and keeps the rest as a backing track, a voice also apart |
| MacBook | `helper.py` | Optional second converter. Downloads nothing itself |
| MacBook | `adder.py` | Behind "Add songs from YouTube" on the website. `service.sh install` or `remove` |
| MacBook | `sync.sh` | Every ten minutes: `collect.py`, `web/build.py`, and publishing |

To add songs from any link or description, an agent follows `.codex/skills/add-music/SKILL.md`.

**From the website:** paste YouTube links under "Add songs from YouTube". `adder.py` looks them up, Claude on the M1 Max tidies the names and spots
duplicates (it has no tools, and without it the names are YouTube's), you check them, and the songs are converted, collected and published. It runs on
the MacBook, which must be awake, and only devices on Tailscale reach it. It publishes `web/` as it is on disk, unfinished changes included.
Requests are in `.local/transcribe/requests/`, and the log is `.local/transcribe/adder.log`.

```sh
zsh transcribe/deploy.sh
ssh m1max 'cd piano-library && nohup zsh run.sh > /dev/null 2>&1 &'
nohup caffeinate -i zsh transcribe/sync.sh > .local/transcribe/sync.log 2>&1 &
nohup caffeinate -i nice -n 5 .local/transcribe/venv/bin/python transcribe/helper.py > .local/transcribe/helper.log 2>&1 &
```

`library/jobs/lists.json` gives the working order, and whether a list is `piano` (already solo) or `split`.
On the M1 Max, `~/piano-library/work.log` shows progress, and `bad/` holds songs that could not be converted.

- YouTube asks for a sign-in after heavy use. The downloader then waits an hour and slows down. Don't work around it.
- Transkun needs torch 2.9.1: newer versions removed `torch.jit.script`. Helper environment:
  `uv venv -p 3.11 .local/transcribe/venv && uv pip install -p .local/transcribe/venv 'torch==2.9.1' 'torchaudio==2.9.1' 'setuptools<81' transkun`
- Recordings (about 45 MB a song) stay in `~/piano-library/audio` on the M1 Max.

Mark new lists `split` in `lists.json`, also when they should be solo piano: `piano` skips the check for other instruments.
For songs that are already converted, `split` keeps the notes when the recording is solo, and otherwise redoes them from the piano stem.

**A singer and a piano:** when six short samples hold a voice and piano and under 5% of anything else, the whole song is split by a dedicated
vocal model (Becruily Deux) instead of the six-stem one. `sampled` in `meta/ID.json` shows what the samples held.

Every such song joins the playlist *Voice and Piano* by itself, after the hand-picked ones: `"duets": true` in `library/curated.json`.

**A singer with a band:** when the samples hold a voice and more than 5% of other instruments, the vocal model takes the voice out first, and the
six-stem model splits what is left. The voice sounds its best that way, and the notes come from the piano alone. It takes about five times as long as
six stems. Besides the whole backing, the voice and the band are saved apart (`apart/`), which `collect.py` lists in `library/voices.json` for
the site's **Voice / Band** choice.

**Choosing yourself:** `"voice": true` in a song's list does the same where the samples miss the singer. `"backing": false` takes the notes from the
piano stem, but makes no backing track.

**Backing tracks are stereo**, with one gain for the whole song. `split.py widen` makes older mono ones again from the kept recordings, without
touching the notes; it skips stereo ones, so it can be stopped and started. The mono originals are in `accomp-mono-backup/` on the M1 Max.

**How a song was made:** each step adds a line to `made.jsonl` on the M1 Max: the date, the model with its settings and version, whether the
notes were heard from the `recording` or the `piano stem`, and the backing's loudness and bit rate. The last line for a part counts. `collect.py` turns
it into `library/made.json`, by library id. Songs from before 2026-12-28 were filled in from files, logs and Git (`filled`); a missing `heard` is unknown.

**Known solo piano:** give a song `"solo": true` in its list to skip splitting. Live recordings need it, as applause can pass for drums.
To correct a song that got a backing track by mistake, add it, delete the song from `meta/`, `midi/` and `accomp/` on the M1 Max, and convert again.

**When a song gets a backing track** (`split.py`): the piano is at most 95% of the sound, and the rest is audible above 250 Hz. Otherwise the song
counts as piano alone and its notes come from the whole recording, so nothing is lost to a wrong split. `collect.py` drops a backing that no
longer qualifies, and `backing.json` names the instrument where it is only one, which the site shows instead of "Backing".
