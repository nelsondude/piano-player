# Automatic tonal variety

2026-09-09. Implemented original major, harmonic-minor, Dorian and Mixolydian
realizations independently of character, meter, blueprint and expression.
The local reference audit motivates diversity; no reference assets enter
composition. Dorian and Mixolydian provide the modal family. This change does
not implement within-piece relative-key modulation.

## Reproduction and evidence

- `uv run python -m unittest discover -s tests -q`: full regression suite.
- `uv run python -m scripts.audit_tonality`: 864 cases (4 modes × 6 characters ×
  3 blueprints × 3 meters × 4 seed/length/control combinations), all pass.
- `uv run python -m scripts.audit_tonality --render`: 12 complete 48-bar
  Kontakt Noire renders: each mode with Flowing/Arch/4/4,
  Reverie/Ground/3/4 and Lyrical/Refrain/12/8. All pass existing audio gates,
  independent tonal-note checks and structural/safety checks.
- `./player --build-only`: installs the native app and engine. The app shows
  the resolved mood during playback. An already-running app needs a restart.
- A fixed example: `uv run python -m piano_player render --seed 2401
  --style flowing --mode dorian --output renders/my-dorian` (one shell line).

Machine-readable evidence: `tonality-scores.json`, `tonality-renders.json`,
`tonality-integration.json` in this directory. Noire state SHA-256:
`b2474fba56d6ea5f981b58d8e224eb917fd82a5b3531fb46849ba8382ee275d7`.
All 12 saved scores were compared with current composition, full WAV hashes
rechecked and audio gates rerun. Maximum rendered peak: 0.303427.
All 36 excerpt hashes are recorded. Audio/MIDI, scores, reference assets and
instrument state remain local and ignored.

## What the checks establish

The tonal audit independently checks actual emitted pitch classes, tonic
quality in the opening, audible characteristic intervals, final bass-root
movement and the closing melody tonic. Corruption tests reject a falsely
labelled mode, wrong cadence bass and removal of the Dorian sixth. The
existing structural audit continues to check recurrence, crest/return,
phrase support, collisions, hand spans, pedal release and foreground balance.
Cadence and ground expectations now explicitly cover the modal grammars.

An isolated RNG resolves mode once per piece. Auto and explicit resolution
produce exactly equal serialized scores after the policy field is normalized.
The desktop's real composition/continuation path is tested over 24 pieces,
including automatic character, blueprint, expression and 12/8 meter.
The 600 sampled default scores have 599 distinct transposition-normalized
pitch/beat/role signatures. Seeds 409 and 519 share that short-form signature
but have different full performed notes; finite thematic grammar can repeat.
221 are minor, 173 major, 100 Dorian and 106 Mixolydian. Counts describe this
sample, not a short-session guarantee or a reference-derived preference.

Sparse new-mode openings receive a quiet tonic third/fifth. Major-IV arrivals
voice the Dorian sixth, and both final bass roots sound even in Spacious.
These are isolated harmonic support notes (`tonal-support`), not a rhythmic
accompaniment pattern. Texture zero still removes patterns; the existing
conditional pattern-subtraction check remains inapplicable at zero texture,
while total-note subtraction, register travel and bass-cycle checks remain
required. Traditional explicit-style Python calls without `mode` retain their
legacy voicing; named mode or auto opts into these new tonal-support notes.

## Listening and limits

Matched anonymous A–D samples: `renders/tonality/index.html`, served locally
at http://127.0.0.1:8766. The answer key is separate in ignored renders.
Each has opening/middle/ending excerpts plus the complete Flowing piece;
two additional forms/meters are available under each sample. Same seed,
C tonic, controls and Noire state; no per-file loudness normalization;
30 ms boundary fades and complete ending tails.

Passing note and audio checks does not establish artistic satisfaction.
User listening feedback is positive: “they definitely sound good!” The user
identified A as major, C as minor, D as minor with brightness, and was unsure
about B. The verified key is A=major, B=Mixolydian, C=minor, D=Dorian.
This closes the listening checkpoint for the matched samples; it does not
establish satisfaction for every possible seed. Acoustic
reference key estimates do not establish that the references use our modes,
and G major/B minor are competing centres rather than relative keys. The
modal pieces deliberately retain stable centres instead of claiming a
within-piece modulation feature. Neither short-session alternation nor an
artistic ranking of these moods is asserted.
