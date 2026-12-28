# Handoff: PianoDisc output over Bluetooth

Status as of 2026-12-18. Everything below is uncommitted on `main`. The
installed `/Applications/Piano Player.app` was rebuilt from this code with
`./player --build-only` before the repo moved here from
`~/Documents/ChatGPT/piano-player`.

## Goal

Let Piano Player play a family member's older PianoDisc player piano. That
system has no Bluetooth MIDI. It plays MIDI encoded as audio on the right
channel ("PianoCD"), sent through a Bluetooth audio receiver on the piano's
audio input. The PianoDisc iQ iPhone app already drives the piano this way, so
the receiver works.

## What was done

The format is undocumented. It was measured from two PianoDisc iQ library MP3s
in `~/Downloads` ("Tropical Breeze" and Mendelssohn "Piano Trio No.1 … Molto
allegro"), which stay out of Git. The format is in `docs/PIANODISC.md`. In short:
- Right channel: a square wave at 2004.5 Hz, about 0.115 peak.
- Symbols are half-cycles: a long one (11 samples at 44.1 kHz) is 0, a short one (5.5 samples) is 1.
- Each byte is a 1 marker, then 8 bits MSB first.
- The bytes are channel-1 MIDI: note-on (velocity 0 = release) and on/off CC64 sustain.
- Library files also carry loud decoy notes bracketed by CC21 *n* … CC22 *n*. We send none.

### Uncommitted files

| File | Change |
|---|---|
| `piano_player/pianodisc.py` (new) | `PianoDiscEncoder`, a streaming block encoder: `schedule()`, `render()`, `stereo()`, `preamble()`, `release_all()`. It tracks held notes and pedal, box-filters edges for the 5.5-sample symbols, and re-sends status after idle gaps. Also has `decode()` (reference decoder for tests), `encode_messages()` (offline), and a CLI: `python -m piano_player.pianodisc in.mid out.wav`. |
| `piano_player/desktop.py` | New `pianodisc` output mode with `OUTPUT_MODES`, `INSTRUMENT_MODES` and `AUDIO_MODES` constants. The audio worker encodes each 2048-frame block's events at exact frames: left channel silent, data on the right. Data level is fixed, so app volume is ignored. 1 s of idle carrier is sent on start/resume and 0.5 s after an output-device switch. Stop/Pause send key and pedal releases and use `stream.stop()` (drain) instead of `abort()`, so the releases reach the piano. `close_output()` now runs before `output_mode` is reassigned, so the old stream closes in its own mode. No plug-in is loaded in this mode. |
| `macos/PianoPlayer.swift` | Output menu gains "PianoDisc", plus a description and a "Preparing PianoDisc…" status. The `usesInstrument` property disables Instrument, Browse, Instrument… and Volume for MIDI and PianoDisc modes. |
| `tests/test_pianodisc.py` (new) | 8 tests: byte framing, MIDI mapping, idle carrier at 11 samples, round trip with latency bounds, signal identical for any block size, 48 kHz, `release_all`, and a desktop-engine test that plays in PianoDisc mode through a fake sink, decodes the stream, and checks releases are drained (`stop` called, `abort` not). |
| `docs/PIANODISC.md` (new) | Setup, format, evidence, limits. |
| `README.md` | Paragraph on Output → PianoDisc, in the native player section. |
| `docs/DECISIONS.md` | 2026-12-18 entry "PianoDisc output". |

Also present but ignored by Git: `renders/pianodisc-test-seed41.wav`, an
84-second composed piece (seed 41, lyrical, 24 bars) encoded as PianoDisc
audio. Use it to test the link from any player without the app.

## How to run and test

```sh
cd /Users/alex/Developer/2026/piano-player
uv run python -m unittest tests.test_pianodisc -v
uv run python -m unittest discover -s tests -q
./player --build-only
uv run python -m piano_player.pianodisc some.mid out.wav
```

The full suite takes about 4 minutes. Quit the app before `./player --build-only`.
The last command encodes a MIDI file for offline tests.

On the piano: connect the Mac to the piano's Bluetooth receiver, choose it in
Control Center → Sound, then Output → PianoDisc → Play. Use a normal Mac
volume, similar to what works from the phone.

## Verified

- Decoding the reference MP3s gives plausible music. With decoys removed, the
  Mendelssohn decodes to a D-minor note collection.
- Re-encoding the 6,854 messages decoded from "Tropical Breeze" gives identical
  messages, and the first burst matches symbol for symbol. The only timing
  outliers were test artifacts at the file start.
- Our signal decodes identically after SBC at 192–328 kbps (44.1 and 48 kHz),
  MP3 at 128 kbps, and Apple AAC at 128–256 kbps. AAC adds junk only where the
  signal is cut off abruptly, the same as for PianoDisc's own signal. Opus at
  96 kbps lost messages.
- All 308 tests passed before the move, including the 8 new ones. The new
  tests also passed in the installed app's bundled engine. `git diff --check`
  was clean.
- The rebuilt app launches, and the binary contains the PianoDisc strings. The
  Output menu itself wasn't opened during checks.

## Not verified

- **Playback on the real piano.** Nothing has been played to it from the Mac yet.
- Our `decode()` is our model of the format, not PianoDisc's hardware decoder.
  Exact symbol-level agreement with library files is strong evidence, but not proof.
- Pedal on the real piano (finding 1 below).
- Behavior when the Bluetooth receiver sleeps or wakes, and whether 1 s of
  preamble is enough for it to wake and the decoder to lock.
- Whether the piano tolerates our re-sent status bytes after idle gaps.
  PianoDisc's encoder keeps running status across gaps. Re-sending is valid
  MIDI, but untested on this hardware.

## Findings from the 2026-12-18 playback audit (another session)

1. **Pedal on the real piano has never been confirmed.** To check the hardware
   chain, play `~/Downloads/01 Tropical Breeze.mp3` (PianoDisc library MP3,
   379 pedal events) through the B06+ receiver at the same volume. If the piano
   pedals, the chain handles pedal. If not, the problem is upstream of Piano
   Player.
2. **Short silences before barlines.** Piece `PP-799c1dbfc332e6294303a1ca` has
   44 complete silences of 53–84 ms just before barlines. Cause:
   - `piano_player/_score_realization.py:166-168` lifts the pedal at
     `attack - 0.09` and re-presses at `attack + 0.115`.
   - `patterns.py:199-206` copies the same rule.
   - In sparse textures nothing is held at the lift: slow mode below Texture
     0.35 (`patterns.py:250`), and accompaniment notes held 78% of the step
     (`patterns.py:166`).

   Proposed fix: legato pedaling. Lift at the new attack (+5–10 ms) and
   re-press ~100 ms later. In simulation this removes every silence in every
   piece checked. Afterwards, recheck the semitone guards in
   `melodic_vocabulary.py:29-40` and `voicing.py:13-25`, which read pedal timing.
   Scratch analysis is in `/tmp/ppdiag/` (temporary, may not survive a reboot).

   This matters more on the real piano, because lifting the damper silences
   the strings outright.

## Related work elsewhere

`~/Developer/pianodisc-bridge` (uncommitted, separate uv project): a realtime
MIDI → PianoDisc bridge.
- It uses a virtual "PianoDisc" MIDI destination for Ableton/DAWs, and
  `--input-port "Piano Player"` for Piano Player's MIDI output mode.
- A CC123/CC120 panic on any channel releases everything.
- 14 tests pass, and loopback latency is about 13 ms before Bluetooth.
- It vendors a copy of `pianodisc.py`. Its brief referenced the old repo path,
  so keep the copies in sync by hand.
- Don't run it while Piano Player's own Output → PianoDisc mode is active.
  Both would send to the same receiver.

## Open questions

- Should the left (accompaniment) channel ever carry the instrument audio, for
  a PianoDisc system with speakers? It's silent now to avoid doubling the piano.
- Should we adopt PianoDisc's running status across gaps, to save bandwidth in
  dense passages? We re-send status for robustness.
- What should the app do while paused? Today the stream is closed and
  reopened with a fresh 1 s preamble. A receiver that sleeps quickly may need
  a longer preamble.
- Should the pedal fix land before or after the first real-piano test? Doing
  it after keeps the two variables apart.

## Next steps

1. Run audit finding 1: play the Tropical Breeze MP3 to the piano through the
   receiver and confirm keys and pedal move.
2. Play `renders/pianodisc-test-seed41.wav` through the same receiver. This
   tests our encoding without the app.
3. In the app: Output → PianoDisc, Play, then Pause, Resume, Seek and Stop,
   confirming no keys or pedal stick after Stop.
4. If 2 fails but 1 works, compare our waveform against the library file on
   that receiver. Try a longer preamble, running status across gaps, and
   amplitude.
5. Commit the PianoDisc work once the user approves.
6. Then fix the pedal-timing silences (finding 2), with tests for the semitone
   guards.
