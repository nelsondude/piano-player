# Decision log

## 2026-09-07 — First checkpoint: real plugin audio
- Start in the empty piano-player repository; prior Ludovico stays untouched.
- First establish a real Kontakt Noire render and repeatable saved state. No substitute piano engine.
- Trial host: Spotify Pedalboard, supporting installed VST3 instruments, MIDI, plugin editor and state persistence. Avoid building a host or DAW integration unless this fails.
- Installed: Kontakt 7/8 VST3; /Users/Shared/Noire Library/Instruments/NOIRE Felt.nki and NOIRE Pure.nki.
- Use uv for Python dependency management. Local notes are the issue tracker; one domain context. User authorized autonomous routine setup, so skip setup-skill interview.
- Validation must join score/performance evidence with actual rendered audio; numeric checks cannot establish artistic quality.

## Prior attempt audit
- Current toneTransportAdapter keeps instrument null; initialization only creates metronome. Note scheduling optional-chains the null instrument, yielding silence.
- Default MIDI playback can select silent audio while no MIDI device is selected, also yielding silence.
- No Kontakt/Noire host or offline audio renderer; MIDI-only exports could pass tests without sound.
- Default form cycles four chords; existing jitter/velocity and fixed bar pedal patterns do not demonstrate convincing performance.
- Audit baseline reported 41 passing test files and 6 failing files (27 tests), including undefined Zustand persistence storage.setItem.
- Decision: clean implementation. Do not import old UI/transport architecture. Preserve the old project untouched.

## Host probe
- Kontakt 7 and 8 both load successfully via Pedalboard. Cold initialization takes tens of seconds; do not mistake it for a hang.
- uv-managed Python exposes a plugin editor but has no registered macOS application surface for UI automation. Trying installed Homebrew framework Python for the one-time setup editor; render runtime remains uv-managed.

## First real Noire audio — passed
- User loaded NOIRE Felt in Kontakt editor and closed it. Saved local state: 796,167 bytes (excluded from Git).
- Fresh uv process restored state and rendered renders/probe.wav: 20.0 seconds, peak 0.0364969, RMS 0.00443055, no clipping/silence. Render took 0.434s after plugin load.
- Kontakt logs a PresetSlotManager missing-slot warning while restoring, but the real instrument produces audio. Track as nonfatal unless output changes.
- Composition review caught wrong diatonic triad indices, incorrect dominant degree, cross-harmony pedal holds, and generation-order overlap shifting melody. These are being corrected with specific regression checks before full render checkpoint.
