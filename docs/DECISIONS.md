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

## Full audio baseline and listener feedback
- Ten consecutive 48-bar renders (seeds 100–109) passed, lengths 164–189s, distinct audio, peaks 0.060–0.072 before gain, no crashes.
- Seed 41: 94.87s, 267 notes, 25 pitches, velocity 42–76, energy/lead-velocity correlation .992, timing SD 11.35ms/max24ms, 49 pedal events.
- Audio input tool explicitly cannot provide listening perception to this model. Structural assessments are score-based; do not claim to have heard output.
- User listened to first sample: sounds very human, but not emotionally engaging. Wants story/whole-song rough draft before detail, constant tension and release. This establishes performance viability but composition is NOT accepted/done.
- Next approach: explicit whole-song/phrase plan drives harmonic pacing, motif evolution, register, rests and dynamics together. One earned apex and a changed return, rather than fixed section loudness.
- Fixed +12dB output gain planned (4x), not per-piece normalization; maintains dynamics while improving conservative initial level. Reverify actual audio after change.

## Continuous playback review
- Playback now keeps only current/next temporary artifacts by default; explicit --keep opts into disk retention.
- Background render errors drain the current tail before surfacing. Slow renders finish the current piece before waiting (a reported gap remains possible under extreme stalls; not claimed gapless under arbitrary host failure).
- Host initialization timeout raised to 120s. Each render writes a partial WAV and publishes its final path only after completion.
- Saved state has a local user-confirmed Noire manifest tied to SHA256; render provenance includes it only while hash matches.
- Real transition check on baseline renders 100→101: 32s excerpt, peak .0436 before output gain, boundary delta .00020, no silence around handoff. This is waveform verification, not aesthetic approval of that key change.

## Story-first revision — first full render passed
- Seed41 story plan: unfinished question; partial answer; outward expansion; retreat at ~52s; development from ~63s; one-bar dominant apex ~117.5s; released return ~141s; tonic coda ~152s. Score duration166.27s plus8s tail.
- Real Noire render:174.27s, peak .466 at fixed gain4. Revised strong audio checks pass. Shared to user for emotional-arc feedback.
- 16 regression tests pass, covering chord spelling, same-key collisions, bounded timing, minimum complete form, story trajectory, transition overload, and missing/truncated/nonfinite audio.
- Correction to prior timeout decision: Pedalboard initialization_timeout is a SOUND-detection warm-up on the empty rack, not simply a constructor deadline. Source inspection proved that raising it delays empty Kontakt. Now zero for the configured host; actual restored-state audio is checked. Startup still ~30s (plugin scan/initialization), versus ~60s baseline. The 120s experiment was stopped before rendering; no user state changed.
