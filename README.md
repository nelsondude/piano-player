# Piano Player

Fresh, seeded neo-classical performances played through a real instrument plugin. The default configuration is your installed Kontakt 8 with NOIRE Felt, and the desktop app can switch to other installed VST3 instruments. No fallback sound engine is included.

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
./play --style reverie --meter 3/4 --right-hand arpeggios
./play render --seed 41          # seeded score + Noire WAV + performed MIDI + report
./play verify --seed 100         # ten consecutive real audio renders and checks
./play verify --style lyrical    # ten seeds within one character
./play setup                     # choose another sound in the plugin editor
```

Requires `uv` and your licensed instrument plugin. Dependencies install through `uv run`. Run from any directory using the absolute path to `play`.

The saved Kontakt state lives in `.local/noire.state` and stays out of Git. To configure another VST3 instrument from the command line, use `./play setup --plugin /path/to/Instrument.vst3 --state .local/other.state`, then pass the same plugin/state options to play. In the desktop app, use the **Instrument** selector: it discovers VST3 bundles in `/Library/Audio/Plug-Ins/VST3` and `~/Library/Audio/Plug-Ins/VST3`, including nested vendor folders. **Browse for VST3…** handles nonstandard locations. Compatible instrument plugins are supported through Pedalboard; effects that do not accept MIDI as instruments are rejected, and universal compatibility is not claimed. Plugin licenses and sample content are never copied into this repository.

On first setup, load `/Users/Shared/Noire Library/Instruments/NOIRE Felt.nki` and close the editor window to capture its state. If activation is requested, complete it through Native Instruments. Empty plugin state will fail the audio checks rather than silently substitute another piano.

Explicit render/verify outputs stay under `renders/` (ignored by Git). Playback uses temporary current/next files and cleans them up; use `--keep` to retain a session. JSON records the original score/performance and the report records audio measurements plus plugin/state provenance. MIDI contains the performed timing in seconds, including rubato and sustain. `Ctrl-C` stops playback. `--gain 4` requests a +12 dB boost; offline renders reduce the whole file uniformly if needed for headroom, preserving relative dynamics.

Composition plans the whole piece before realizing notes: question, partial answer, rising tension, retreat, a continuous expressive crest, release and changed return. A mode-native harmonic behavior connects the opening and later phrases through related chords, harmonic rhythm and bass movement. Seeded motifs, transformed phrases, contrasting textures, shared tempo movement, hand offsets and repedaling follow that plan. The default 48-bar form varies in pace between pieces. CLI continuous playback renders the next piece while a background audio writer plays the current one and mixes its opening under the previous piece's release tail. A slow render is reported rather than concealed.

Verification checks real audio duration, activity, peak, velocity spread and structural correlation, bounded timing, sustain events, pitch/harmonic movement and distinct renders across seeds. These checks catch defects; they do not prove artistic quality or that a listener will mistake it for a pianist. See `docs/DECISIONS.md` for checkpoint evidence and current limitations.

Musical profiles are `spacious`, `lyrical`, `flowing`, `driving`, and `unfolding`; `auto` varies them across consecutive pieces. Profiles change phrase length, accompaniment, texture, rubato and tempo trajectory. Themes are generated from a constrained idea grammar and developed through question/answer, sequence, fragmentation and return. Reference measurements and their limits are documented in `docs/audit/REFERENCE_AUDIT.md`. To exercise all five profiles through the actual plugin: `uv run python -m scripts.verify_styles --count 10`.

## Right-hand ideas

**Right-hand idea** chooses what carries the tune: **Auto**, **Melodic line**,
**Arpeggios**, **Voiced chords**, or **Held top note**. Every character supports
all four ideas. Auto chooses per piece; the other choices favor that source
throughout its development and return. Arpeggios are actual right-hand melody
notes, with an eighth-note grid that can include longer landings and breaths. Held top note sustains an upper voice while
the harmony moves below it. Texture still controls accompaniment.

CLI: `./play --right-hand arpeggios --meter 3/4`. The native app and CLI default
to Auto. Direct Python callers can pass `customization={'right_hand':'auto'}`;
omitting this new setting preserves their existing melodic-line behavior.

**Arpeggio shape** offers Auto, Rising, Falling, Wave, Rolling, Anchored,
Converging/diverging, and Fixed irregular. The shape is chosen once per piece;
register travel, rhythm, and cycle timing develop it across phrases. Patterns
can cross bar lines, and planned sevenths or selected diatonic ninth/sixth tones
can supply color in moving sections.
Anchored variants include a held upper note with movement below. Auto right-hand
mode uses this preference whenever it chooses an arpeggio piece.

CLI: `./play --right-hand arpeggios --arpeggio-shape rolling --meter 3/4`.
Python: `customization={'right_hand':'arpeggios','arpeggio_shape':'rolling'}`.

**Chord shape** offers Auto, Block chords, Spread chords, Thumb then upper pair,
Upper pair then thumb, Roll upward, and Roll downward. Auto retains a main shape,
uses a related contrast in moving sections, and occasionally rolls an entrance
or return. Moving sections
may add a compatible ninth or sixth; planned sevenths remain available. The
right hand stays within a comfortable span. Held top note can prepare a tone
over one harmony, sustain it across the next, then resolve down by step.

CLI: `./play --right-hand chords --chord-shape thumb-dyad --meter 3/4`.
Python: `customization={'right_hand':'chords','chord_shape':'thumb-dyad'}`.

## Native macOS player

```sh
./player
```

Builds and opens **Piano Player.app** in `/Applications`. After the first build, open it directly from Finder or Spotlight. Requires macOS 13 or later and Apple's Swift command-line tools to build; tested on this Mac's macOS 26.4. The app offers Previous/Next, Play/Pause (Space), ±10-second seek controls, a position scrubber, five characters or automatic variety, a remembered Coherence slider, and live volume. Pause retains the current piece and position; Next starts a newly generated piece, while Previous returns to the most recent different piece in History. It continuously composes new pieces until paused. Character changes apply when starting a new session.

The window is native SwiftUI, with no browser runtime. Choose **Keyboard** for performed keys, **Aurora** for luminous ribbons, **Orbit** for a celestial map of moving pitches, or **Kaleidoscope** for a shaded 3D tunnel of mirrored facets. The Metal visualizers keep moving while paused. Their expand button opens edge-to-edge full screen with a compact, always-visible playback dock: previous/next, ±10-second seek, play/pause, and a timeline scrubber. Press **Space** to play/pause or **Escape** to return. The visualizer can also be shown or hidden. A persistent Python process keeps the selected instrument loaded between Stop and Play. Desktop playback processes short MIDI/audio blocks, so you can leave **Instrument…** open and hear edits while music plays. The next score is composed ahead of time. The app prepares a fresh score on launch and after musical setting changes. Plug-in startup time varies; Kontakt is comparatively slow on this machine. Closing the app shuts down its engine, with a bounded grace period for a stuck plugin.

Choose **Output → MIDI** to expose a virtual macOS MIDI source named **Piano Player** without loading an instrument, or **Both** to send the performed MIDI while also playing the selected plug-in. Notes, velocities, releases, and sustain retain the composed performance timing. In Ableton Live, enable the Piano Player input, arm a MIDI track, and monitor that track through any instrument and effects you choose. **Panic · Release all notes** and Stop clear queued events and send sustain-off, all-notes-off, and all-sound-off on every MIDI channel.

Playback follows the current macOS default output, including headphones, AirPods, and external audio devices. If the default changes while music is playing, the app moves the live stream to the new device without reloading Kontakt. Choose the desired device in macOS Control Center when more than one output is connected.

The playback engine is bundled inside the app, while each Mac keeps its instrument configuration under `~/Library/Application Support/Piano Player`. The app doesn't need the project in Documents at playback time. Neither your plugin nor its sample library is copied. Re-run `./player` with the app closed to deploy code/configuration changes. `./player --build-only` builds/installs without opening it.

### Install on another Mac

Download **Piano-Player-macos.zip** from the repository's Releases page, unzip it, and drag **Piano Player.app** into `/Applications`. The first launch may require right-clicking the app and choosing **Open**, because release builds are ad-hoc signed rather than notarized. The other Mac must be running macOS 13+ and use the same processor architecture as the release build. It must also have a compatible VST3 instrument installed and licensed (or use **Output → MIDI**). The app will create its own local instrument settings; plugins, licenses, samples, and saved Kontakt patches are intentionally not distributed.

Maintainers can create the release archive locally with `scripts/package_macos_app.sh`. The resulting zip is ignored by Git and is uploaded to GitHub Releases instead. See [the release process](docs/RELEASING.md) for versioning, verification, tagging, and publishing.

If playback shows **Something needs attention**, use **Reveal Logs** in the app. Send both `~/Library/Logs/Piano Player/app.log` and `~/Library/Logs/Piano Player/engine.jsonl` with the app version and macOS version; the logs record the engine path, selected plug-in, native process exit status, and Python failure traceback without copying instrument state or license material. Release 0.1.2 and later include a self-contained Python standard library, so no Python or uv installation is needed on the receiving Mac.

Playback now varies piece lengths and avoids adjacent automatic character repeats. `./play --bars 48` still pins a session to a fixed length. Explicit renders continue to default to 48 bars.

For reproducible audio checks, startup measurements and local diagnostics, see [the development loop](docs/DEVELOPING.md). Arrangements vary the early route and proportions while preserving the main crest and resolution; see [arrangement policy](docs/ARRANGEMENTS.md).

Adjust how literally a piece recalls its theme with [Coherence](docs/COHERENCE.md), also available as `--coherence 0…1` (default `0.7`).

The **Instrument** selector switches among installed VST3 bundles; **Instrument…** opens the selected plug-in's real editor while music keeps playing. Hear patch and layer changes live; close the window or click **Close instrument** to save without stopping playback. Your choice and each plug-in's edited state survive app rebuilds. See [Instrument setup and layering](docs/INSTRUMENTS.md).

Choose **Expression** for phrase breathing, and personalize any character with **Pace**, **Texture**, **Touch**, and **Coherence**. Open **Personalize** for visible explanations and **Reset to defaults**. Preferences are remembered. See [the customization guide](docs/PERSONALIZE.md) for combinations and reproducible comparisons.

The composer also uses sparse inner-voice replies, brief prepared suspensions and occasional closing ornaments. See [musical devices and evidence](docs/MUSICAL_INTEREST.md).

### Song blueprints

Blueprints choose the large-scale structure; `--style` still chooses how the piano realizes it.

- `developmental_arch`: the established development, single apex, changed return and coda. This remains the default, including the existing seeded `arch`/`echo`/`surge` variants.
- `refrain`: recognizable home sections alternate with two contrasting episodes.
- `ground`: a recurring harmonic ground supports successive variations and a subtractive ending.

Use `uv run python -m piano_player render --seed 2401 --style flowing --blueprint refrain --output renders/refrain`.
Use `--blueprint auto` for reproducible selection across the library. Omission retains the existing default structure and notes; alternate-meter support releases receive a narrow hand-span safety correction documented in the audit. Scores and render reports record the resolved blueprint. The native player continues its existing default; these new structures are available through the Python API and CLI as optional variety; the blinded comparison preferred the existing arch default.

Verify with `uv run python -m unittest discover -s tests -q`, `uv run python -m scripts.audit_blueprints --output docs/audit/blueprints.json`, and `uv run python -m scripts.verify_blueprints`. The last command renders the saved user-owned Noire state and creates anonymous opening/middle/ending excerpts in ignored `renders/blueprints/blind/`. Technical variety is not a claim of artistic improvement.

### Expression

Choose **Auto · each piece** for automatic variety, or **Restrained**, **Natural** (default), or **Expansive** in the native player to control phrase speedups, slowdowns and dynamic swells together. The character and blueprint shape the response; important endings breathe more than ordinary phrases. Stop playback to change Expression, then Play. Your choice is saved and continues across songs. Pace still controls overall speed; Touch controls attack weight.

CLI example: `uv run python -m piano_player render --style flowing --meter 3/4 --expression 1 --output renders/expressive-waltz`. Values0–1 are supported;0/.5/1 correspond to the three native choices. Measurements and design details: [docs/EXPRESSION.md](docs/EXPRESSION.md).

Auto picks a reproducible expression for each track, usually Natural, guided by character and blueprint. The player shows its current choice. CLI: `--expression auto`.


Automatic playback now chooses a reproducible tonal mood for each piece:
minor, major, Dorian or Mixolydian, independently of Character and Blueprint.
Pin it with `--mode major`, `--mode minor`, `--mode dorian` or
`--mode mixolydian`; `--mode auto` is the CLI default. The same seed and
settings reproduce the same music. Python callers using an explicit style
can opt in with `compose(..., mode="auto")`; omitted mode retains that style's
legacy tonality. These original modal grammars use distinct tonic qualities,
characteristic intervals and cadences; they do not import reference material.


Continuous playback defaults to **Auto · Smooth journey**. It chooses related
keys and modes together, eases each opening's pace and touch, and lets the
previous piano ending decay before the next opening. Use the native Journey
picker or `--journey shuffle` for independent moods. A named CLI `--mode`
keeps that mode fixed. The current tonic and mode appear during native playback.
See [docs/JOURNEY.md](docs/JOURNEY.md) for behavior, evidence and limits.

Choose a fixed Mood in the native app when you want every new piece to stay
Minor, Major, Dorian, or Mixolydian. Auto retains tonal variety. Smooth Journey
can still move through compatible home keys when a mood is fixed.


New pieces choose from 20 additional arpeggio, broken-chord, alternating-chord,
held/pulsed-chord and combined accompaniment patterns. Each piece establishes a
small palette suited to its character and meter, with contrasting episodes and
familiar returns. Five additional melodic phrase shapes provide connected lines,
earlier answers and sustained gestures alongside the existing call/response.
This applies automatically to new generations; archived pieces retain their
original performance. See [phrase variety and research](docs/PHRASE_VARIETY.md).

Lydian and **6/8 · Lilting** are available in Mood and Meter, including Auto.
New pieces can use two- or four-bar ostinati, sparse delayed counter-melodies,
contextual varied repetition and asymmetric phrasing controlled by Expression.
See [musical extensions and validation](docs/MUSICAL_EXTENSIONS.md).
