# Piano Player

Piano music from performed notes, played on a real PianoDisc player piano, an instrument plug-in or a sampled piano.
This repository holds **two separate apps** that share one MIDI library:

| | [Desktop app](#desktop-app) | [Web app, "Piano radio"](#web-app) |
| --- | --- | --- |
| What it is | Native macOS app and command line | Password-protected website for a phone |
| Plays | New pieces, from its own composer or the Aria model, and the library | The library, and a changing station by Aria |
| Sound comes from | Your VST3 plug-in (such as Noire), MIDI out, or a PianoDisc piano | A sampled piano or Rhodes, or a PianoDisc piano |
| Backing tracks | Not yet | Yes |
| Works offline | Yes | Yes, for downloaded songs |
| Built with | SwiftUI and Metal, with a Python engine | Plain JavaScript on Vercel, no build step |
| Code | `macos/`, `piano_player/` | `web/` |
| Start it | `./player` | See [Web app](#web-app) |

They don't talk to each other. `web/build.py` exports the library from the Mac to the website, and each app makes its own sound.
The recordings-to-MIDI pipeline in `transcribe/` fills the library for both.

**Contents:** [How it works](#how-it-works) · [Web app](#web-app) · [Desktop app](#desktop-app)

## How it works

There are three ways to get music in, one common form in the middle (performed notes), and three ways to play it.

```mermaid
flowchart LR
  REC[Recording] --> DL[Download on the M1 Max]
  DL --> SPLIT[Split into six stems]
  SPLIT -->|piano| AMT[Transkun: audio to MIDI]
  SPLIT -->|everything else| BACK[Backing track]
  CAP[Disklavier captures<br/>MAESTRO] --> LIB
  COMP[Seeded composer] --> NOTES
  AMT --> LIB[(MIDI library)]
  LIB --> NOTES[Notes, velocity, pedal]
  NOTES --> VST[VST3 instrument<br/>Mac app]
  NOTES --> PD[PianoDisc signal<br/>Mac app and web]
  NOTES --> VP[Sampled piano<br/>web]
  BACK --> PD
  BACK --> VP
```

| Part | Used by | Code | More |
| --- | --- | --- | --- |
| Composer and playback engine | Desktop | `piano_player/` | [Decisions](docs/DECISIONS.md), [ADRs](docs/adr/) |
| Native Mac app | Desktop | `macos/` | [below](#native-macos-player) |
| Recordings to MIDI | Both | `transcribe/` | [transcribe/README.md](transcribe/README.md) |
| Library | Both | `piano_player/library.py` | [docs/LIBRARY.md](docs/LIBRARY.md) |
| New music from the Aria model | Both | `aria/`, `piano_player/aria.py`, `web/station.py` | [docs/ARIA.md](docs/ARIA.md) |
| PianoDisc signal | Both, one version each | `piano_player/pianodisc.py`, `web/public/encoder.js` | [docs/PIANODISC.md](docs/PIANODISC.md) |
| Phone player, "Piano radio" | Web | `web/` | [web/README.md](web/README.md) |

### We store notes, not recordings

A song is a list of events: which key, how hard, when, and when the pedal moves. The sound is made again at playback,
by a real piano, a plug-in or a sampled piano. This has a few consequences:

- **It is tiny.** The site's 1,862 songs, about 107 hours of music, take 17 MB as notes. As CD audio they would take about 68 GB.
- **One file plays anywhere**, and speed or touch can change without degrading audio.
- **It downloads quickly for offline use.**

The library keeps the original MIDI unchanged and adapts it only at playback. For the web, `web/build.py` packs each event into a
few bytes: milliseconds since the last event (7 bits per byte), key, and velocity. Key 192 means the pedal.

The exception is the backing track, for songs that are not piano alone. Voices, drums and strings can't be reduced to piano
notes, so 250 songs also keep compressed audio of everything *except* the piano (about 390 MB as published).

The library, backing tracks, samples and plug-in state are not in this repository. Only the code is.

### The ML pipeline: recording to MIDI

Two pretrained models do the work, on an M1 Max reached over SSH. Nothing is trained here.

1. **Find.** `match.py` finds a recording for each track of a playlist, and `find.py` searches from a hand-written list.
2. **Download.** `worker.py` fetches one recording at a time, pausing between them and slowing down when refused.
3. **Split** (`split.py`). BS-RoFormer, run through `audio-separator`, separates a recording into six stems: piano, vocals,
   drums, bass, guitar and other. Lists already known to be solo piano skip this step.
4. **Decide what the song is.** Separation is imperfect, so the share of energy in each stem is measured:
   - *Solo:* the piano is over 95% of the sound, or the rest is inaudible above 250 Hz. The notes come from the **original
     recording**, because traces in the other stems are mostly the piano itself, and splitting would lose notes.
   - *With accompaniment:* the notes come from the **piano stem**, and the other stems become the backing track.
   - *No piano:* the song is skipped.

   For anything over 90 seconds, six 5-second samples are split first. If they are clearly piano alone, the full split is skipped.
5. **Transcribe.** [Transkun](https://github.com/Yujia-Yan/Transkun) turns piano audio into notes with onset, release, velocity and pedal.
6. **Collect.** `collect.py` copies results to the MacBook, removes duplicates by hash, runs basic checks and adds them to the
   library. `sync.sh` repeats this every ten minutes and publishes the site.

Transcribed timing, velocity and pedal are estimates. The MAESTRO pieces are different: a Disklavier recorded the pianist's actual
keys and pedal, so the library marks them as recorded on a real piano.

### From a MIDI note to the PianoDisc sound

The sound is not music. It is the MIDI data itself, sent as a buzz, much like an old dial-up modem. The piano's PianoDisc box
listens to the buzz, reads the MIDI back out of it, and moves the keys. Here is middle C, struck at velocity 80:

**1. The note is three numbers.** This is ordinary MIDI: "note on", which key, how hard.

| | Note on | Key 60 (middle C) | Velocity 80 |
| --- | --- | --- | --- |
| As bits | `10010000` | `00111100` | `01010000` |

**2. A 1 goes in front of each number**, so the piano can tell where it starts. `10010000` becomes `1 10010000`.

**3. Each bit becomes a stretch of flat signal.** The signal is only ever high or low, and it flips after every bit. How long it
waits before flipping is the bit: a **short** wait (5.5 samples, 0.12 ms) is 1, and a **long** wait (11 samples, 0.25 ms) is 0.
The first number looks like this:

```
bit      1 1 0   0   1 0   0   0   0
high     ┌─┐ ┌───┐   ┌─┐   ┌───┐   ┌───
low     ─┘ └─┘   └───┘ └───┘   └───┘
```

**4. Those flips are the sound.** A speaker moves in and out with the signal, so flipping thousands of times a second is a tone:

- No notes: all 0s, a steady whine at about 2,000 Hz.
- A note: a mix of 0s and 1s, which flip up to twice as fast (about 4,000 Hz). It is heard as a tiny chirp in the whine.
- A busy passage: many chirps in a row, a harsh buzz.

The whole middle C takes 5.4 ms. Letting go of the key is a second message, the same but with velocity 0. The pedal has its own.
Notes go one after another, so a ten-note chord is spread over about 33 ms.

**5. The piano reverses it.** It times the gaps between flips, turns them back into bits and then MIDI, and strikes the key. The
buzz is on the right channel only, which goes to the piano's decoder. The left channel goes to the speakers, so in normal use nobody hears the buzz.

The buzz doesn't contain the sound of a piano, and its pitch has nothing to do with the note. The strings make the music.

### Reverse engineering the PianoDisc signal

A PianoDisc system plays a real piano from ordinary stereo audio: music for the speakers on the left channel, and control data
for the keys on the right, which sounds like a harsh buzz. The format is undocumented, so it was worked out from two
PianoDisc iQ library MP3s by measuring the right channel:

1. **Carrier.** It is a continuous square wave at a constant level (about −19 dBFS). With no notes, it idles at 2004.5 Hz.
2. **Bits.** The time between zero crossings takes only two values, 11 samples or 5.5 samples at 44.1 kHz. Each half-cycle is one
   bit: long is 0, short is 1.
3. **Bytes.** Idle is all zeros, so a 1 marks the start of a byte. Eight data bits follow, most significant first, with no stop bit.
4. **Meaning.** The bytes are plain MIDI on channel 1: note-on (velocity 0 is a release) and sustain pedal (CC64, on or off).
5. **Decoys.** The files also hold loud fake notes, bracketed by CC21 and CC22, which the piano ignores. We don't send any.

```
idle          0     0     0          long half-cycles, 2004.5 Hz
byte 0x90     1   1 0 0 1 0 0 0 0    marker, then 8 bits
middle C on   0x90  0x3C  velocity   three bytes, about 5 ms
```

To check the reading, the decoded messages were encoded again. All 6,854 messages in a four-minute reference decoded identically, and the
bursts matched symbol for symbol. The reference files are not in the repository.

### Making the signal reliable

`piano_player/pianodisc.py` is the encoder, with a matching decoder for tests. `web/public/encoder.js` is the same encoder in the browser.
The Mac app streams it block by block; the web player renders a whole song to a WAV in a worker.

- **Exact timing.** A short half-cycle is 5.5 samples, so edges can fall inside a sample. That sample gets an in-between value, which
  keeps the edge in place without drift.
- **Locking on.** About a second of idle carrier comes first, so the piano's decoder is ready for the first note.
- **Lossy links.** The MIDI status byte is sent again after every idle gap, so a dropped byte does less damage. Our decoder reads the
  signal back correctly after SBC (the usual Bluetooth codec), 128 kbps MP3, and Apple AAC.
- **Volume is velocity.** Turning the audio down would weaken the data, so the app's volume changes how hard keys are struck. The signal level stays fixed.
- **Nothing stays held.** Stop, pause, skip and seek release every held key and the pedal first.
- **On/off pedal.** PianoDisc has no half-pedal, so pedal values become up or down.

### Putting the stems back together

The original mix is never restored. The piano part is played by the piano, and everything else comes from the speakers:

```
left channel    vocals + drums + bass + guitar + other   →  speakers
right channel   piano notes as PianoDisc data            →  keys and pedal
```

1. **Mix.** `split.py` sums the five non-piano stems to one mono track, at −18 LUFS so songs are about equally loud.
2. **Pack.** `web/build.py` cuts it into 20-second AAC parts that overlap slightly, because Safari decodes long files very slowly.
   They are kept in private storage, apart from the site.
3. **Rejoin.** The browser decodes the parts and crossfades the overlaps into one continuous track.
4. **Combine.** The encoder writes the backing to the left channel and the data to the right, in **one stereo file**. Both share the
   same samples, so they can't drift apart.
5. **Line up.** A piano's hammers and the speakers don't respond equally fast. **Line up the speakers** plays a note and a click
   together, asks which came first, and saves the delay on that phone.

At any speed other than 100%, the piano plays alone, because only notes can be respaced. The Mac app does not play backing tracks yet.

### The virtual piano (web app)

For headphones, the web player renders the same notes on a sampled Yamaha C5 (Salamander Grand Piano) or a 1977 Rhodes.
`virtual.js` picks a sample for each note and blends loudness between velocity layers; `mixer.js` adds them up with reverb and the backing track.

The whole song is rendered to a WAV before it plays, instead of live, because a locked phone suspends live Web Audio. The mixer is
plain arithmetic for a related reason: Safari's own sample players sometimes dropped audio, and this gives the same result every time.

### The composer (desktop app)

Original pieces use no ML model. They come from seeded rules: the whole piece is planned first (form, harmony, theme, one main climax,
a changed return), and only then turned into notes with rubato, dynamics and pedalling. The same seed and settings give the same piece.
It runs in the desktop app only; see [Desktop app](#desktop-app) for using it. `scripts/superhuman/` separately composes library pieces that no two hands could play.

### What has not been proven

The checks confirm that signals decode, audio is present and timing holds. They can't say whether a transcription is musical. Library
pieces stay unreviewed until someone listens. The PianoDisc output has played on a real piano with the right notes; see
[the notes from that session](docs/LIBRARY.md#real-piano) about its pedal.

## Web app

Piano radio plays the library from a phone, through headphones or to the piano over Bluetooth. It has playlists, a queue,
backing tracks, speed control, and downloads for playing without internet. It does not compose new pieces.

```sh
uv run --no-sync python web/build.py          # export the library to the site; also uploads new backing tracks
uv run --no-sync python web/piano.py          # once: build the sampled pianos
cd web && npm i && npx vercel env pull        # once: access to backing track storage
cd web && SITE_PASSWORD=test node dev.mjs     # preview at http://localhost:4173
cd web && npx vercel deploy --prod            # publish
```

Setup, code layout and behavior are in [web/README.md](web/README.md).

## Desktop app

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

### Right-hand ideas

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

### Native macOS player

```sh
./player
```

Builds and opens **Piano Player.app** in `/Applications`. After the first build, open it directly from Finder or Spotlight. Requires macOS 13 or later and Apple's Swift command-line tools to build; tested on this Mac's macOS 26.4. The app offers Previous/Next, Play/Pause (Space), ±10-second seek controls, a position scrubber, five characters or automatic variety, a remembered Coherence slider, and live volume. Pause retains the current piece and position; Next starts a newly generated piece, while Previous returns to the most recent different piece in History. It continuously composes new pieces until paused. Character changes apply when starting a new session.

The window is native SwiftUI, with no browser runtime. Choose **Keyboard** for performed keys, **Aurora** for luminous ribbons, **Orbit** for a celestial map of moving pitches, or **Kaleidoscope** for a shaded 3D tunnel of mirrored facets. The Metal visualizers keep moving while paused. Their expand button opens edge-to-edge full screen with a compact, always-visible playback dock: previous/next, ±10-second seek, play/pause, and a timeline scrubber. Press **Space** to play/pause or **Escape** to return. The visualizer can also be shown or hidden. A persistent Python process keeps the selected instrument loaded between Stop and Play. Desktop playback processes short MIDI/audio blocks, so you can leave **Instrument…** open and hear edits while music plays. The next score is composed ahead of time. The app prepares a fresh score on launch and after musical setting changes. Plug-in startup time varies; Kontakt is comparatively slow on this machine. Closing the app shuts down its engine, with a bounded grace period for a stuck plugin.

Choose **Output → MIDI** to expose a virtual macOS MIDI source named **Piano Player** without loading an instrument, or **Both** to send the performed MIDI while also playing the selected plug-in. Notes, velocities, releases, and sustain retain the composed performance timing. In Ableton Live, enable the Piano Player input, arm a MIDI track, and monitor that track through any instrument and effects you choose. **Panic · Release all notes** and Stop clear queued events and send sustain-off, all-notes-off, and all-sound-off on every MIDI channel.

Choose **Output → PianoDisc** to play a PianoDisc player piano: the app streams PianoDisc's audio-encoded MIDI (data on the right channel) to the current macOS output, such as a Bluetooth receiver connected to the piano's audio input, without loading an instrument. See [PianoDisc output](docs/PIANODISC.md).

Playback follows the current macOS default output, including headphones, AirPods, and external audio devices. If the default changes while music is playing, the app moves the live stream to the new device without reloading Kontakt. Choose the desired device in macOS Control Center when more than one output is connected.

The playback engine is bundled inside the app, while each Mac keeps its instrument configuration under `~/Library/Application Support/Piano Player`. The app doesn't need the project in Documents at playback time. Neither your plugin nor its sample library is copied. Re-run `./player` with the app closed to deploy code/configuration changes. `./player --build-only` builds/installs without opening it.

#### Install on another Mac

Download **Piano-Player-macos.zip** from the repository's Releases page, unzip it, and drag **Piano Player.app** into `/Applications`. The first launch may require right-clicking the app and choosing **Open**, because release builds are ad-hoc signed rather than notarized. The other Mac must be running macOS 13+ and use the same processor architecture as the release build. It must also have a compatible VST3 instrument installed and licensed (or use **Output → MIDI**). The app will create its own local instrument settings; plugins, licenses, samples, and saved Kontakt patches are intentionally not distributed.

Maintainers can create the release archive locally with `scripts/package_macos_app.sh`. The resulting zip is ignored by Git and is uploaded to GitHub Releases instead. See [the release process](docs/RELEASING.md) for versioning, verification, tagging, and publishing.

If playback shows **Something needs attention**, use **Reveal Logs** in the app. Send both `~/Library/Logs/Piano Player/app.log` and `~/Library/Logs/Piano Player/engine.jsonl` with the app version and macOS version; the logs record the engine path, selected plug-in, native process exit status, and Python failure traceback without copying instrument state or license material. Release 0.1.2 and later include a self-contained Python standard library, so no Python or uv installation is needed on the receiving Mac.

Playback now varies piece lengths and avoids adjacent automatic character repeats. `./play --bars 48` still pins a session to a fixed length. Explicit renders continue to default to 48 bars.

For reproducible audio checks, startup measurements and local diagnostics, see [the development loop](docs/DEVELOPING.md). Arrangements vary the early route and proportions while preserving the main crest and resolution; see [arrangement policy](docs/ARRANGEMENTS.md).

Adjust how literally a piece recalls its theme with [Coherence](docs/COHERENCE.md), also available as `--coherence 0…1` (default `0.7`).

The **Instrument** selector switches among installed VST3 bundles; **Instrument…** opens the selected plug-in's real editor while music keeps playing. Hear patch and layer changes live; close the window or click **Close instrument** to save without stopping playback. Your choice and each plug-in's edited state survive app rebuilds. See [Instrument setup and layering](docs/INSTRUMENTS.md).

Choose **Expression** for phrase breathing, and personalize any character with **Pace**, **Texture**, **Touch**, and **Coherence**. Open **Personalize** for visible explanations and **Reset to defaults**. Preferences are remembered. See [the customization guide](docs/PERSONALIZE.md) for combinations and reproducible comparisons.

The composer also uses sparse inner-voice replies, brief prepared suspensions and occasional closing ornaments. See [musical devices and evidence](docs/MUSICAL_INTEREST.md).

#### Song blueprints

Blueprints choose the large-scale structure; `--style` still chooses how the piano realizes it.

- `developmental_arch`: the established development, single apex, changed return and coda. This remains the default, including the existing seeded `arch`/`echo`/`surge` variants.
- `refrain`: recognizable home sections alternate with two contrasting episodes.
- `ground`: a recurring harmonic ground supports successive variations and a subtractive ending.

Use `uv run python -m piano_player render --seed 2401 --style flowing --blueprint refrain --output renders/refrain`.
Use `--blueprint auto` for reproducible selection across the library. Omission retains the existing default structure and notes; alternate-meter support releases receive a narrow hand-span safety correction documented in the audit. Scores and render reports record the resolved blueprint. The native player continues its existing default; these new structures are available through the Python API and CLI as optional variety; the blinded comparison preferred the existing arch default.

Verify with `uv run python -m unittest discover -s tests -q`, `uv run python -m scripts.audit_blueprints --output docs/audit/blueprints.json`, and `uv run python -m scripts.verify_blueprints`. The last command renders the saved user-owned Noire state and creates anonymous opening/middle/ending excerpts in ignored `renders/blueprints/blind/`. Technical variety is not a claim of artistic improvement.

#### Expression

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
