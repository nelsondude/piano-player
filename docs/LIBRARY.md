# MIDI library

Performed piano MIDI, played in the app (**Library** button) or from the command line.
Code: `piano_player/library.py`, `macos/LibraryView.swift`, and the `library` command in `desktop.py`.
Files and `manifest.json` live in `library/` in this folder, outside Git, so `git clean -x` would delete them. The app
finds them through a link at `~/Library/Application Support/Piano Player/Library`; keep that link if this folder moves.

```sh
uv run python -m piano_player.library list
uv run python -m piano_player.library play "clair de lune" --output pianodisc
uv run python -m piano_player.library play einaudi --shuffle          # Noire through the Mac
uv run python -m piano_player.library add recording.wav --title "New Home" --composer "Austin Farwell"
uv run python -m piano_player.library add-list songs.txt             # file or URL | title | composer
uv run python -m piano_player.library fetch                          # MAESTRO starter set
```

Pause the desktop app first: only one program should drive the piano. While playing: Enter pauses,
`n`/`b` skip, a number seeks to that second, `q` stops and releases the keys and pedal.

## Sources

- **MAESTRO v3** (17 pieces): MIDI captured from pianists on Disklaviers. CC BY-NC-SA 4.0, so personal
  use. Clair de Lune is cut from a 2006 recording of the full *Suite bergamasque*.
- **Transcriptions** (the rest, mostly the Study Music playlist): made from recordings with Transkun; a
  few older files used ByteDance's model. Timing, velocity and pedal are estimates. Personal use only.
- **Superhuman** (22 pieces, genre `experimental`): composed by code in `scripts/superhuman/`. `--install` replaces them.
- **Gospel Piano** and **Polyrhythms**: curated from the `gospel.json` and `patterns.json` jobs, solo piano only. Polyrhythms also lists the six pieces in `scripts/superhuman/rhythms.py`.
- Bulk transcription runs on the M1 Max in `~/piano-library`. See `transcribe/README.md`. `add` runs Transkun locally in an isolated
  `uvx` environment. Playback never loads it.

## Decisions (2026-12-18)

- Store MIDI unchanged. Adapt only at playback: PianoDisc gets pedal up/down changes, because it has no
  half-pedal, and `--softest N` lifts quiet notes if the real piano drops them.
- `DesktopEngine` has a `library` command, so transport, pause, seek and every output are shared with
  generated music. Library pieces stay out of generated History.
- In PianoDisc mode the app's volume slider scales key-strike velocity (`pianodisc.soften`, floor 20).
  Releases, pedal and the data level never change. Keep the Mac's volume fixed.
- `check()` records measured facts and warnings, not a quality score; `reviewed` stays false until
  someone listens. `scripts/library_audio.py` renders through Noire and compares with the recording.

## Real piano

- 2026-12-18: the user played Clair de Lune and New Home through B06+. Notes were right but there was
  almost no sustain. The files and encoded signal had the pedal down 91% and 96% of the time. The pedal
  solenoid engaged but did not lift the dampers fully; the user adjusted the linkage nut and reported it
  working. Check the mechanism before changing pedal code.
- The new volume behaviour has not been heard on the piano yet.

## Browsing and the web player

- The app's Library is its own window (⌘L): songs, artists, favorites, playlists, genre and mood. **Recorded on a Real
  Piano** holds the pieces whose `method` is a Disklavier capture (MAESTRO).
- `genre` and `mood` are stored in the manifest by `library.browse`. Mood only reflects note density and strike strength.
- Jazz was limited to tracks YouTube credits to listed solo piano albums. Bossa nova and *Maybe Happy Ending* are solo
  performances picked from search results by title; the manifest records the performer.
- `web/` is a password-protected phone player for the same library. See `web/README.md`.
- 2026-12-18: YouTube began asking the M1 Max to sign in after heavy use. Download one song at a time with pauses,
  and wait an hour when that happens.

## Merging with `codex/pianodisc-foundation`

Both trees edit `desktop.py`, `pianodisc.py` and `PianoPlayer.swift`. Keep these when merging:
`library_root`, the `library` command, `queued_piece` in `_piece`, the history bypass, `schedule_strikes`
and `soften`; in Swift, `playLibrary`, `stepLibrary`, `playOriginal` and the Library sheet.
`player` must compile `LibraryView.swift`.
