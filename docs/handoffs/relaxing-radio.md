# Handoff: relaxing piano radio station (written for the stopped session)

Session "Relaxing piano radio station for the Disklavier" was interrupted twice, the second time just as it began writing this file. This summary was reconstructed from its files on disk by the "Sustain pedal usage in piano output" session on 2026-12-18.

## Goal (as it was given)

A "relaxing piano" radio station for the player piano that mixes newly generated pieces with existing songs converted to piano MIDI.

Since then the user has broadened the goal. Piano Player should produce great-sounding piano music in many genres, through deterministic, non-deterministic and blended routes, and play existing YouTube/Spotify playlists on the PianoDisc. The user notes Piano Player **already effectively has a radio** (`./play --forever`, styles, history/ratings). So what carries over from this work is mostly **sources, curation and playlist conversion**, not the queue itself.

## What was built — in Ludovico, not Piano Player

All of it is **uncommitted on `main` in `~/Developer/ludovico`**. It wasn't on its own branch, so it's mixed with three other sets of uncommitted work:
- the user's own voicing edits
- the sustain-pedal/tempo/dynamics session's changes
- `tools/ai_performer/` from the AI-model session

Radio files (new):
- `src/renderer/radio/`:
  - `radioController.ts`: the queue/on-air state machine. It prefetches the next track 1.5 s after a track starts, lets the strings ring 2.5 s after the last note, and pauses 1.2 s after Skip.
  - `station.ts`: curation. It weights relaxing presets (Una Mattina, Adieux and Intro favoured; Divenire, Dietro Casa and Experience rare), plays at 78–90% of reference tempo within 52–80 bpm, uses lengths of 32/40/48 bars and piano-friendly keys, and has a "softness" velocity scaler with a 0.14 floor for the player piano.
  - `sources.ts`: the source interface. `generated` is implemented; `library` (converted songs) and `ai` are declared but **not wired**.
  - `radioPlayback.ts`, `types.ts`, `random.ts`, `stationInstance.ts`.
- `src/renderer/stores/radio.ts`, `src/renderer/hooks/useRadio.ts`, `src/renderer/panels/RadioPanel.tsx`: the UI (play/skip, now playing, source mix, softness, gap).
- Tests: `tests/renderer/radioController.test.ts` and `tests/renderer/radioStation.test.ts`. All 16 pass.

Radio edits to existing Ludovico files:
- `src/renderer/layout/{Workspace.tsx,defaultLayouts.ts,panelRegistry.tsx}`
- `src/renderer/transport/{controller.ts,usePlaybackSession.ts,toneTransportAdapter.ts}`
- `src/renderer/hooks/useAudioEngine.ts`

`toneTransportAdapter.ts` also has tempo-map changes from the pedal session.

Not done:
- `docs/RADIO.md` is referenced in code comments but was never written.
- Audio→MIDI conversion of existing songs, caching, and the `library`/`ai` sources weren't started.
- Nothing was verified on the real piano.

## What carries over to Piano Player

- **Curation rules:** relaxing-preset weighting, a calm tempo band, softness with a player-piano velocity floor, ring-out before the next piece, and skip handling. Compare these with Piano Player's existing continuous playback before porting anything. It already crossfades the next piece's opening under the previous release tail.
- **A source abstraction** where each source just yields a playable piece: generated, converted song, or AI. That maps naturally onto playlist conversion and the AI route.
- **Playlist conversion, the main missing piece:**
  - A YouTube or Spotify playlist turns into tracks, then audio, then a piano performance.
  - Solo-piano sources should be recreated faithfully. Full-band songs need a playable piano *cover*, not a raw transcription.
  - Spotify gives no audio, so tracks would have to be matched to audio elsewhere. Respect each service's terms; no DRM circumvention.
  - Conversion may run on the M1 Max; Ludovico's `tools/download_youtube_and_analyze.py` and the `remote-stems` skill show SSH offload patterns.
  - Converted tracks need caching, and the next track must be ready before the current one ends.
- **Verification idea from the user:** recreations of real recordings can be scored automatically against the source. Use note-level similarity for solo piano, and melody/harmony similarity for full-band songs, always alongside playability checks. Brand-new pieces are judged by the user's ear.

## Open questions

- Should the Ludovico radio code stay in Ludovico (commit it on a branch), or be dropped now that Piano Player is the focus? It's untangled from the other uncommitted Ludovico work only by file. The user should decide before any Ludovico commit.
- Which playlist sources and genres come first?

## Suggested skills

- `remote-stems`: offloading audio download and separation to the M1 Max.
- `track-analysis`: understanding a source song before arranging it for piano.
- `tdd`, `verification-before-completion`: for the conversion pipeline and the similarity scoring.
