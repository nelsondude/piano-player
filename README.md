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

## Native macOS player

```sh
./player
```

Builds and opens **Piano Player.app** in `~/Applications`. After the first build, open it directly from Finder or Spotlight. Requires macOS 13 or later and Apple's Swift command-line tools to build; tested on this Mac's macOS 26.4. The app offers Play/Stop (Space), five characters or automatic variety, a remembered Coherence slider, and live volume. It continuously composes new pieces until stopped. Character changes apply when starting a new session.

The window is native SwiftUI, with no browser runtime. A separate persistent Python process owns Kontakt and the audio stream; it keeps the instrument loaded between Stop and Play. The app silently prepares one new piece when opened, after Stop, and when you change character or Coherence. Play uses that verified piece once ready (about 0.45 seconds to the first device write in our probe). Cold Kontakt loading still takes about 30 seconds on this machine; you can press Play while it warms. Closing the window or quitting shuts down the engine. A stuck plugin is force-terminated after a short shutdown grace period.

The deployed engine and its private copy of your instrument configuration live under `~/Library/Application Support/Piano Player/engine`. The app doesn't need the project in Documents at playback time. Neither your plugin nor its sample library is copied. Re-run `./player` with the app closed to deploy code/configuration changes. `./player --build-only` builds/installs without opening it. This is a local build, not a notarized distributable for other Macs.

Playback now varies piece lengths and avoids adjacent automatic character repeats. `./play --bars 48` still pins a session to a fixed length. Explicit renders continue to default to 48 bars.

For reproducible audio checks, startup measurements and local diagnostics, see [the development loop](docs/DEVELOPING.md). Arrangements vary the early route and proportions while preserving the main crest and resolution; see [arrangement policy](docs/ARRANGEMENTS.md).

Adjust how literally a piece recalls its theme with [Coherence](docs/COHERENCE.md), also available as `--coherence 0…1` (default `0.7`).

**Instrument…** opens the connected plugin's real editor. Change patches or layer instruments inside Kontakt, then close the window or click **Done** to save and prepare fresh audio. Kontakt layers should receive MIDI channel 1/Omni and output to st.1. Your edited setup survives app rebuilds. See [Instrument setup and layering](docs/INSTRUMENTS.md).

Personalize any character with **Pace**, **Texture**, **Touch**, and **Coherence**. Open **Personalize** for visible explanations and **Reset to defaults**. Preferences are remembered. See [the customization guide](docs/PERSONALIZE.md) for combinations and reproducible comparisons.
