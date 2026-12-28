# Handoff: sustain pedal, PianoDisc pedal diagnosis, Ludovico expression work

Date: 2026-12-18. Source session: "Sustain pedal usage in piano output" (worked from `~/Developer/ludovico`).

## Where the user is now

The user wants to focus on **Piano Player** (this repo). Most of this session went into **Ludovico** (`~/Developer/ludovico`), a separate Electron app that generates Einaudi-style pieces. The user only realised late in the session that these are two different apps. Both reach the player piano:

- **Piano Player:** its own PianoDisc output (`piano_player/pianodisc.py`) sends audio over Bluetooth to the "B06+" receiver.
- **Ludovico:** Web MIDI → `~/Developer/pianodisc-bridge` (virtual "PianoDisc" MIDI destination) → the same Bluetooth receiver. The bridge vendors Piano Player's encoder.

The repo moved today from `~/Documents/ChatGPT/piano-player` to `~/Developer/2026/piano-player`:
- `git worktree repair` was run for `.local/phrase-end-baseline`.
- `.venv` was rebuilt with `uv sync`.
- The uncommitted PianoDisc work from the "Piano Player Bluetooth PianoDisc output" session moved intact. Its handoff is in this folder.
- Old absolute paths remain only in historical docs and audit JSON under `docs/`. They are records; leave them.

## Piano Player: the open problem (start here)

### 1. Abrupt silences come from pedal timing, not the score

Piece `PP-799c1dbfc332e6294303a1ca` (unfolding, 3/4, 66 BPM, F♯ minor, Texture 0.30) has **44 complete silences** in 134.6 s:
- each lasts 53–84 ms
- each starts about 0.1 beat before a barline and ends at the downbeat

Mechanism:
- `piano_player/_score_realization.py:166-168` lifts the pedal at `attack - 0.09` and re-presses at `attack + 0.115`.
- `piano_player/patterns.py:199-206` (`refresh_pattern_pedals`) duplicates that rule for accompaniment bars.
- `piano_player/expression.py:174-182` keeps those offsets under rubato.
- Accompaniment notes last `step*.78` (`patterns.py:166`, `:152`), and Texture < 0.35 switches to slow mode with single notes (`patterns.py:250`). So in sparse pieces no key is held when the pedal lifts, and the sound stops.

Silences caused by pedal lifts, by piece:

| piece | silences | lifts that cause silence |
|---|---|---|
| 799c (sparse) | 44 | 85% |
| 486cc1f5 | 39 | — |
| cfe1eb4f | 30 | — |
| 05b7fcd4 (dense driving 12/8) | 10 | 13% |

About 98% of lifts come before the next attack in every stored piece.

**Proposed fix (not applied):** use legato/syncopated pedaling. Lift at the new attack (+5–10 ms) and re-press ~100 ms later while the new keys are held.
- Simulated on the stored scores, this removes all silences in every piece checked.
- Afterwards, check the semitone guards that assume the previous keys are up before the re-press: `melodic_vocabulary.py:29-40` and `voicing.py:13-25`.
- Ludovico got the same fix today. Its `src/engine/pedal.ts` is a reference implementation: lift at the earliest humanized onset of the new harmony, re-press after `clamp(0.7 × held bass duration, 70, 120) ms`, change at harmony/bass changes, and hold longer when pedal openness is high.

### 2. Pedal on the real piano is unverified

Piece `PP-05b7fcd473b9b417382d5eb2` "doesn't seem to pedal". Its score has 157 pedal events, and Piano Player's live encoder → decoder round-trip returns all of them, at most 11 ms late. `docs/DECISIONS.md` ("2026-12-18 — PianoDisc output") says playback on the real piano was never confirmed.

Hardware check:
1. Play the PianoDisc library MP3 "Tropical Breeze" in `~/Downloads` (379 pedal events) through the B06+ receiver at the same Mac volume.
2. If the piano doesn't pedal, the cause is the piano's pedal mechanism or setting, or the receiver chain.
3. If it does pedal, compare Piano Player's encoded signal with that MP3. Suspects are how status bytes are re-sent after gaps, and the CC21/CC22 messages Piano Player drops as "decoys".

Pedal-only test: `uv run python -m piano_player.pianodisc test.mid test.wav` on a MIDI file with long pedal holds and staccato notes, then play the WAV to the piano.

Scratch analysis scripts are in `/tmp/ppdiag/` (`gaps.py`, `lifts.py`, `sim.py`, `burst.py`, `ref.py`, `*.legato.json`). `/tmp` is temporary, so copy anything worth keeping.

## Ludovico: done in this session (uncommitted)

All of this is uncommitted in `~/Developer/ludovico`, mixed in with the user's own uncommitted voicing work (`barTexture.ts`, `harmonySettings.ts`, `voiceLeading.ts`, `realize.ts` hunks, `stores/harmony.ts`, `tests/engine/voicingPath.test.ts`). The user was asked whether to commit and hasn't answered. Use `git diff` there for details.

**Sustain pedal**
- `src/engine/pedal.ts` produces `GeneratedPiece.pedal`.
- `src/renderer/midi/MidiOutputScheduler.ts` sends CC64 on channels 0 and 1 and re-presses the pedal on start and loop.
- `src/engine/midi-export.ts` writes the pedal track.
- Bug fixed: `@tonejs/midi` expects CC values in 0–1. Writing raw `127` ended up as CC64 = 1 (pedal up), so earlier exports never pedalled.

**Tempo shaping**
- `src/engine/agogics.ts` produces `GeneratedPiece.tempoShape`, applied through `buildPieceTempoMap` in `src/engine/tempoMap.ts`:
  - tempo tracks energy (±8%)
  - phrase lean and phrase-end ritardando
  - section-end breaths, deepest around the climax
  - two-bar final ritardando
- Calibrated against local-onset timing measured from `analysis/*.mid`.

**Dynamic arc**
- `src/engine/dynamicArc.ts`: bar loudness follows smoothed intensity, calibrated to the reference range (median ~60, quietest → loudest ~42 → 69).

**UI and tests**
- New Dynamics sliders "Dynamic arc" and "Tempo shaping" (0–2) in `src/renderer/panels/transport/TransportDynamicsPopover.tsx`. They map to `DynamicsParams.dynamicArc` and `tempoShaping`.
- New tests: `tests/engine/pedal.test.ts`, `tests/engine/agogics.test.ts`, `tests/renderer/midiOutputScheduler.test.ts`.
- `npm test` has the same 27 failures as clean `HEAD` (zustand persist storage missing in jsdom). `npm run build` passes.

These ideas transfer to Piano Player if wanted. Its README says it already has "shared tempo movement" and phrase planning, so measure before porting.

## Other sessions (each wrote, or was asked to write, a handoff here)

See `README.md` in this folder.

## Suggested skills

- `diagnose`: for the pedal-silence bug and the hardware pedal check (reproduce → instrument → fix → regression test).
- `tdd`: when changing `_score_realization.py` / `patterns.py` pedal timing. Add a regression test asserting no "nothing sounding" gaps for a sparse slow-mode piece.
- `verification-before-completion`: run Piano Player's own verify (`./play verify --style unfolding`, `uv run python -m scripts.verify_styles --count 10`) and `uv run pytest` before claiming the fix works.
- `remote-stems`: if the radio or AI work offloads audio→MIDI or model inference to the M1 Max over SSH.
- `requesting-code-review`: before committing the pedal change, since it affects pieces the user already likes.
