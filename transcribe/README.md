# Turning recordings into piano MIDI

A song goes: playlist → YouTube recording → M1 Max downloads and converts it → library → website and Mac app.

| Where | Script | What it does |
| --- | --- | --- |
| MacBook | `playlist.py` | Saves a Spotify playlist's tracks to `library/playlists/` |
| MacBook | `match.py` | Finds a recording of each track and writes a song list to `library/jobs/` |
| MacBook | `find.py` | Without a playlist: searches for solo piano recordings of a hand-written list in `library/wanted/` |
| MacBook | `deploy.sh` | Copies scripts and lists to the M1 Max |
| M1 Max | `run.sh` | Runs everything below until it is done |
| M1 Max | `worker.py` | Downloads, and converts with Transkun (`model.py`) |
| M1 Max | `split.py` | For lists marked `split`: separates the piano and keeps the rest as a backing track |
| MacBook | `helper.py` | Optional second converter. Downloads nothing itself |
| MacBook | `sync.sh` | Every ten minutes: `collect.py`, `web/build.py`, and publishing |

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

**When a song gets a backing track** (`split.py`): the piano is at most 95% of the sound, and the rest is audible above 250 Hz. Otherwise the song
counts as piano alone and its notes come from the whole recording, so nothing is lost to a wrong split. `collect.py` drops a backing that no
longer qualifies, and `backing.json` names the instrument where it is only one, which the site shows instead of "Backing".
