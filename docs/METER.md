# Meter

Choose **Meter** below Character in the player. Stop playback to change it; the choice is saved and applies to subsequent pieces, including continuous playback.

- **4/4 · Steady**: four quarter-note beats. The existing generation is unchanged.
- **3/4 · Waltz**: three quarter-note beats, eighth-note support and lighter offbeats. Closing tonic arrivals land on the third beat. At the same Pace and bar count, pieces are shorter than 4/4.
- **12/8 · Rolling**: four dotted-quarter pulses, each containing three eighths. Melodic long-short figures and selected complete three-note accompaniment pulses give the builds a rolling motion. Pace controls the main pulse; the internal MIDI quarter-note BPM is 1.5 times that pulse rate.

All characters work with all three meters. There are no meter changes within a piece. The existing phrase plan, harmonic journey and returning theme are shared; `meter.py` realizes their rhythm into the selected meter. This deliberately avoids three independent composition engines. The source theme and story plan remain in canonical coordinates; emitted notes, bar metadata and tempo map describe the actual selected meter.

Rubato stretches the shared clock without adding beats. Articulation and pedal can cross barlines. Notes retain their bounded expressive offsets in milliseconds. Rhythmic realization adjusts onset subdivisions and accompaniment accents, preserves articulation length, and resolves same-key collisions after quantization. 12/8 adds selected middle eighths in active sections, respecting Texture and leaving the retreat/coda spacious.

CLI examples:

```sh
uv run python -m piano_player render --meter 3/4 --style lyrical --seed 1022
uv run python -m piano_player play --meter 12/8 --style flowing --forever
```

MIDI export includes the selected time signature and tempo map, with a dotted-quarter metronome click for 12/8. Score units are always quarter notes (3 per 3/4 bar, 6 per 12/8 bar). Validation checks those boundaries, note subdivisions, bass downbeats, performed times, real audio, dynamics, pedal and pitch/harmonic movement. It does not claim to transcribe meter from audio or judge emotional appeal.

Reproduce the new-meter audio audit with `uv run python -m scripts.verify_other_meters`: ten consecutive seeds per meter, spread across all five characters. Evidence: `docs/audit/other-meters.json`. Original 4/4 audits remain historical checkpoints. Tests also cover MIDI timing roundtrips, invalid meter input, damaged barlines/subdivisions and replacing a prepared piece when meter changes.
