# Piano Player

Fresh, seeded neo-classical piano performed through a real instrument plugin. The default configuration is your installed Kontakt 8 with NOIRE Felt. No fallback piano engine is included.

```sh
./play
```

This loads the saved local instrument, composes a new piece, renders and checks the audio, and plays it through the default speakers. Initial Kontakt loading takes roughly 30 seconds on this machine. Subsequent pieces render much faster than playback.

```sh
./play --forever                 # continuous new pieces in related keys
./play --pieces 3                # finite connected session
./play --style driving           # sustained forward motion
./play --style spacious          # slower, longer phrases
./play --style unfolding         # slow opening that gathers pace
./play render --seed 41          # seeded score + Noire WAV + performed MIDI + report
./play verify --seed 100         # ten consecutive real audio renders and checks
./play verify --style lyrical    # ten seeds within one character
./play setup                     # choose another sound in the plugin editor
```

Requires `uv` and your licensed instrument plugin. Dependencies install through `uv run`. Run from any directory using the absolute path to `play`.

The saved state lives in `.local/noire.state` and stays out of Git. To configure another VST3 instrument, use `./play setup --plugin /path/to/Instrument.vst3 --state .local/other.state`, then pass the same plugin/state options to play. Compatible instrument plugins are supported through Pedalboard; universal compatibility is not claimed. Native Instruments licenses and sample content are never copied into this repository.

On first setup, load `/Users/Shared/Noire Library/Instruments/NOIRE Felt.nki` and close the editor window to capture its state. If activation is requested, complete it through Native Instruments. Empty plugin state will fail the audio checks rather than silently substitute another piano.

Explicit render/verify outputs stay under `renders/` (ignored by Git). Playback uses temporary current/next files and cleans them up; use `--keep` to retain a session. JSON records the original score/performance and the report records audio measurements plus plugin/state provenance. MIDI contains the performed timing in seconds, including rubato and sustain. `Ctrl-C` stops playback. `--gain 4` applies a fixed +12 dB gain; lower it for louder third-party presets. It does not normalize each piece or flatten dynamics.

Composition plans the whole piece before realizing notes: question, partial answer, rising tension, retreat, a single apex, changed return and release. Seeded motifs, transformed phrases, contrasting textures, harmonic pacing, shared tempo movement, hand offsets and repedaling follow that plan. The default 48-bar form varies in pace between pieces. Continuous playback renders the next piece while a background audio writer plays the current one and mixes its opening under the previous piece's release tail. A slow render is reported rather than concealed.

Verification checks real audio duration, activity, peak, velocity spread and structural correlation, bounded timing, sustain events, pitch/harmonic movement and distinct renders across seeds. These checks catch defects; they do not prove artistic quality or that a listener will mistake it for a pianist. See `docs/DECISIONS.md` for checkpoint evidence and current limitations.

Musical profiles are `spacious`, `lyrical`, `flowing`, `driving`, and `unfolding`; `auto` varies them across consecutive pieces. Profiles change phrase length, accompaniment, texture, rubato and tempo trajectory. Themes are generated from a constrained idea grammar and developed through question/answer, sequence, fragmentation and return. Reference measurements and their limits are documented in `docs/audit/REFERENCE_AUDIT.md`. To exercise all five profiles through the actual plugin: `uv run python -m scripts.verify_styles --count 10`.
