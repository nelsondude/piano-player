# Handoff: pianodisc-bridge (live MIDI → PianoDisc audio)

Written 2026-12-18 by the session that built it. Project: `~/Developer/pianodisc-bridge`.

## Goal

A small standalone macOS tool that turns live MIDI into PianoDisc audio in real
time, so the PianoDisc player piano (audio in over a Bluetooth receiver) can be
played from Ableton Live, Piano Player's MIDI output, or any other MIDI app. A
typical use is replaying a recorded piano performance from Ableton.

It exposes a virtual CoreMIDI destination named **PianoDisc** (for DAWs and
Web MIDI). It can also connect to existing MIDI sources by name
(`--input-port`, for Piano Player). It encodes each message at its exact sample
inside the next audio block and streams stereo to an audio output: data on the
right, optional accompaniment from an audio input on the left.

## Encoder is vendored from Piano Player: keep them in sync

`src/pianodisc_bridge/pianodisc.py` is a copy of this repo's
`piano_player/pianodisc.py`. As of this writing they differ only by one comment
line ("Vendored unchanged from piano-player…"). `docs/PIANODISC.md` is copied
too, with a header added.

**If a pedal-encoding or pedal-timing fix (or any format fix) lands in
`piano_player/pianodisc.py`, copy it into the bridge too**, then run its tests
(`uv run pytest`) and `uv run pianodisc-bridge loopback-test`. To check for
drift:

```bash
diff ~/Developer/pianodisc-bridge/src/pianodisc_bridge/pianodisc.py ~/Developer/2026/piano-player/piano_player/pianodisc.py
```

The bridge also has pedal logic of its own, in `realtime.py`, layered on top of
the encoder. A pedal fix may need matching changes there:
- CC64 is on/off at 64 (from `message_bytes`). Values that don't change the
  pedal state are dropped. The state starts as "unknown", so the first pedal
  message always goes out.
- CC123/CC120 on any channel calls `encoder.release_all()` immediately. That
  lifts held keys, always sends pedal-off, and drops input scheduled in the
  last ~13 ms. Repeats while nothing is down are skipped.
- Ctrl-C calls `release_all()`, waits until the bytes have been rendered, plus
  device latency and a 0.3 s tail, then closes the output.

## Status

Done (all in `~/Developer/pianodisc-bridge`):
- uv project (Python 3.12). Deps: numpy, mido, python-rtmidi, sounddevice,
  soundfile; pytest for dev.
- CLI:
  - `pianodisc-bridge [--output DEV] [--input DEV] [--input-port SRC]... [--port-name NAME]`
  - `--list-devices`
  - `encode in.mid out.wav` (offline)
  - `loopback-test` (end-to-end latency through BlackHole)
- Modules:
  - `realtime.py`: clock-independent scheduler, panic/pedal handling, accompaniment ring buffer, MIDI stamping.
  - `bridge.py`: CoreAudio wiring, open-with-timeout, shutdown.
  - `midi_inputs.py`: virtual destination plus named sources, polled every 1 s to connect and reconnect.
  - `loopback.py`, `encode.py`.
- 14 pytest tests, all passing:
  - decoder round trip of a 612-message performance
  - frame-accurate placement of raw MIDI bytes at every block phase, for 64-, 256- and 1024-frame blocks
  - preamble hold, late-arrival recovery, channel merge, pedal dedupe
  - Piano Player's 16-channel Stop panic
  - Ctrl-C release and drain, accompaniment buffer, `encode`
  - `--input-port` connect / lose / reconnect (fake rtmidi)
- README with setup for Ableton and Piano Player, latency notes, and Track Delay compensation.

**Uncommitted:** `git init` was run (branch `main`), but there are **no commits**.
Everything is untracked: `.gitignore`, `.python-version`, `README.md`, `docs/`,
`pyproject.toml`, `src/`, `tests/`, `uv.lock`. There is no remote.

## Install and run

```bash
cd ~/Developer/pianodisc-bridge && uv sync
```

```bash
uv run pianodisc-bridge --list-devices
```

The default output is the macOS default (on this Mac that's `B06+`, Bluetooth).
The bridge prints `Ready:` after 1 s of idle carrier. Ctrl-C releases everything
cleanly. Before using it on the piano, set System Settings → Sound → *Play sound
effects through* to the MacBook speakers, because alert sounds would corrupt
the data channel.

**Ableton Live**
1. `uv run pianodisc-bridge --output "B06+"`
2. Live → Settings → Link, Tempo & MIDI → MIDI Ports: `Out: PianoDisc` → Track on.
3. On the MIDI track, set MIDI To = `PianoDisc`.
4. Optional accompaniment: set Live's audio output to `BlackHole 2ch` and add
   `--input "BlackHole 2ch"`. That goes to the left channel.
5. Compensate latency with a negative Track Delay on the MIDI track when the
   piano has to line up with other audio (see the README).

**Piano Player, Output → MIDI** (virtual *source* "Piano Player")

```bash
uv run pianodisc-bridge --output "B06+" --input-port "Piano Player"
```

Start order doesn't matter: the bridge waits for the source and reconnects if
Piano Player restarts. Stop's 48-message panic (CC64/123/120 × 16 channels)
becomes one release. Don't run Piano Player's own Output → PianoDisc mode at
the same time, because both would write to the same Bluetooth output.

**Ludovico, Web MIDI output** (`src/renderer/hooks/useMidiOutput.ts`,
`src/renderer/midi/MidiOutputScheduler.ts`)
1. Run the bridge (virtual destination "PianoDisc").
2. In Ludovico's MIDI output port list, pick `PianoDisc`. Web MIDI in Electron
   lists CoreMIDI destinations.
3. Ludovico sends hands on channels 1/2, which the bridge merges. It sends the
   pedal on both channels; dedupe drops the copy. Stop sends CC64/123/120 on
   all 16 channels, which becomes one release.
4. **Not tried yet, and there's a likely timing problem; see open question 1.**

## Verified vs. not

Verified on this Mac (no piano, no Bluetooth; audio only went to BlackHole):
- Loopback, BlackHole 2ch at 48 kHz with 256-frame blocks, 122 messages: from
  MIDI arrival to the start of the decoded message, min 12.76 / median 12.99 /
  max 13.24 ms, σ 0.10 ms. The whole message is received at ~16.4 ms. The
  shutdown releases arrived. Data: `docs/loopback-blackhole-48k.json`.
- A live `--input-port` run using Piano Player's real `VirtualMidiOutput` class
  (loaded from `piano_player/midi_output.py`): it connected after a late start,
  timing was correct, and Stop became 2 note-offs plus 1 pedal-off. Quitting
  was detected, and the virtual destination kept working.
- The accompaniment input path (BlackHole → left channel) carries audio.

**Not verified:**
- **Anything on the real piano**: keys, velocity, and especially the **sustain
  pedal** (also unconfirmed for Piano Player's own PianoDisc output). Same
  encoder, so the same open question.
- Bluetooth latency. The README's 150–250 ms is a typical A2DP figure, not a
  measurement. The calibrated scheduling latency on the BT output is also
  unknown, since nothing was played to `B06+`.
- Ableton end to end: port visibility, Track Delay, and how Live timestamps MIDI.
- Ludovico end to end (open question 1).
- 44.1 kHz loopback. Only 48 kHz was measured, because BlackHole hung once in
  CoreAudio when asked to switch rates. The bridge now times out after 15 s
  instead of hanging.

## Open questions

1. **Senders that timestamp MIDI ahead.** The bridge stamps each message when it
   arrives; python-rtmidi only exposes deltas, not CoreMIDI packet timestamps.
   Ludovico's `MidiOutputScheduler` calls `output.send(bytes, futureTimestamp)`
   with a 0.5-beat lookahead. If CoreMIDI hands those packets to a virtual
   destination right away instead of at their timestamps, notes will play early
   in lookahead-sized chunks, and the rhythm will be wrong. Ableton may do the
   same on a smaller scale.
   - Test: play Ludovico into the bridge, with output on BlackHole and
     `--verbose`. Then compare decoded timing with the piece, or adapt
     `loopback.py`.
   - Fixes:
     - (a) route via `IAC Driver Bus 1` (a driver, so CoreMIDI should deliver
       at the timestamp) with `--input-port "IAC Driver Bus 1"`;
     - (b) replace python-rtmidi's virtual port with a CoreMIDI
       `MIDIDestinationCreate` read proc (pyobjc/ctypes) that uses packet
       timestamps;
     - (c) have Ludovico send with no timestamp.
2. Pedal on the real piano: does the piano honor CC64 127/0 on channel 1 as
   encoded? This is the shared question with Piano Player.
3. How much delay the piano's mechanics add, which affects the Track Delay value.
4. If a Piano Player source disappears and reappears within the 1 s poll, the
   bridge keeps a stale connection. Rare; it would need endpoint IDs, which
   rtmidi doesn't expose.

## Next steps

1. Confirm Piano Player's Output → PianoDisc plays the real piano, pedal
   included. Then run the bridge on `B06+` with `--input-port "Piano Player"`;
   it uses the same signal.
2. Try Ableton: replay a recorded performance and check the pedal.
3. Resolve open question 1 for Ludovico (and check Ableton the same way).
4. Measure Bluetooth latency roughly: a click track plus a PianoDisc note on
   each beat, recorded on a phone. Put the number in the README.
5. Commit the bridge (nothing is committed yet). Optionally move it under
   `~/Developer/2026/` next to Piano Player, or into the Piano Player repo,
   since the encoder is shared.
6. Keep the vendored encoder in sync with `piano_player/pianodisc.py`.

Shared notes from the original sessions:
`~/Library/Application Support/Claude/side-session-notes/local_36354aa4-8586-46bc-858a-0e8fd665dcc0/pianodisc-bridge.md`.
