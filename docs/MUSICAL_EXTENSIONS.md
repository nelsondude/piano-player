# Phrasing, recurring figures and modal colour

New generations support Lydian and 6/8 in the native Mood/Meter pickers and
CLI (`--mode lydian --meter 6/8`). Auto includes both. Existing archived
performances retain their saved notes and timing.

Expression controls a shared asymmetric push/relax gesture as well as phrase
breathing. The first half of a bar moves forward; the second eases back. The
final performance clock applies the gesture, preserving the phrase's planned
crest and cadence depth. It scales with Restrained/Natural/Expansive, including
resolved Auto. MIDI, pedals and audio consume that same clock.

Two new ostinati have two- and four-bar contours. Their rhythmic/voicing-index
identity survives changes of chord and melodic phrase. They restart with a
formal returning section, so a short refrain recovers its original phase.
The existing voicing policy adapts chord members with small register travel;
protected arrivals and low Texture can interrupt or thin the figure.

Arrangement can schedule a delayed second voice in an available mobile phrase.
It echoes the previous bar's melodic direction, has its own lower register,
two spaced attacks per bar and a closing rest, and stays quieter than the lead.
A feasible entry replaces the normal right-hand decoration and reduces active
left-hand support. Unsafe or isolated gestures are omitted. This is a sparse
initial echo vocabulary, not a general counterpoint solver.

6/8 uses three quarter-note score units but two dotted-quarter pulses. Native
accompaniment distinguishes it from the three quarter pulses of 3/4. Dense lead
material is fitted to six eighth-note slots while retaining its head and final
arrival. Quarter BPM is 1.5 times the felt dotted-quarter pace, including
expression, journey handovers and MIDI export.

Lydian uses 1–2–3–#4–5–6–7. Its four harmonic behavior families emphasize I/II,
vi and iii, and close II–I. They avoid treating the diminished #iv as an ordinary
major-mode IV. The harmonic planner remains the only chord-selection owner.
Journey uses the corresponding shared pitch collection (C Lydian/G major).

Varied repetition now chooses a changing layer and tail treatment from phrase
function and seeded context instead of a fixed rotation. It can keep an exact
statement, alter one tail event, develop the tail sequentially, or transform its
contour. The head and arrival remain recognizable. Arrival/preparation roles
exclude larger transformations; Coherence raises the chance of literal recall.
A changing harmony or register retains the existing melodic variant. Required
formal returns and a ground's harmonic cycle remain protected. This supports
plain/varied/plain/developed relationships without forcing every phrase through
a prescribed sequence.

## Ownership and vertical slices

- `tonality.py`, `harmonic_behavior.py`, `harmony.py`: modal material, harmonic
  plan and cadence; CLI/desktop controls, journey and independent tonal audit
  complete the Lydian slice.
- `meter.py`: rhythmic remapping; `patterns.py`: native-meter attacks;
  `expression.py`: final clock; final-score/MIDI checks complete the meter slice.
- `patterns.py`: multi-bar accompaniment vocabulary and realization. Its cycle
  phase follows section-local score position, not the shorter melodic phrase.
- `arrangement.py`: immutable second-voice entry and hand-activity decisions;
  `countermelody.py`: concrete delayed voice feasibility and realization;
  finalization handles sustain conflicts and physical note releases.
- `repetition.py`: contextual variation choices; the planning pipeline coordinates
  familiar/changing layers; `ideas.py` realizes relative motif transformations.
- `expression.py`: bounded performance shaping and synchronized seconds. There
  is no separate timing clock or post-render audio effect for rubato.

## Research and interpretation

[Open Music Theory: compound meter](https://viva.pressbooks.pub/openmusictheory/chapter/compound-meters-and-time-signatures/)
distinguishes two dotted beats in 6/8 from simple triple meter.
[Its diatonic modes chapter](https://viva.pressbooks.pub/openmusictheory/chapter/diatonic-modes/)
provides the scale basis for Lydian. The authored harmonic behaviors are this
project's compositional choices, not a claim of a mandatory modal cadence.

[Open Music Theory: the sentence](https://openmusictheory.github.io/sentence)
explains basic-idea repetition, recognition through rhythm/contour and a
continuation directed toward a cadence.
[Salley, On Duration and Developing Variation](https://www.mtosmt.org/issues/mto.15.21.4/mto.15.21.4.salley.php)
discusses growth through reworking musical ideas. Those concepts motivate
retaining the head and transforming the tail; they do not prescribe the
specific probabilities, a/a′/a″ schedule or transformations used here.

[Open Music Theory: counterpoint](https://viva.pressbooks.pub/openmusictheory/part/counterpoint/)
emphasizes linear relationships and imitation. The implementation uses a delayed,
harmonically adapted echo as an intentionally limited starting vocabulary.
Asymmetric push/relax timing is a design choice requested for this instrument,
not a universal rule of expressive performance.

## Validation and listening

`uv run python -m unittest tests.test_musical_extensions -q` checks complete
emitted scores for mode/meter integration, ostinato continuity, second-voice
identity and bounded motivic transformation. The full regression suite covers
legacy forms, customization, harmony, releases and desktop lifecycle.

`uv run python -m scripts.verify_musical_extensions` creates fourteen full
owned-Kontakt/Noire renders, source/state hashes, MIDI and joint audio/score
checks. Five saved pre-change seed-310 scores provide matched comparisons in
`renders/astra/listening.html`. Audio remains local and ignored by Git.
Automated signal checks establish technical behavior; listener preference and
whether the extra material improves musical expression still require listening.

[Open Yale Courses: ostinato form](https://oyc.yale.edu/music/musi-112/lecture-14)
provides examples of persistent repeated figures and changing musical context.
[Hatten on expressive closure](https://www.mtosmt.org/issues/mto.14.20.4/mto.14.20.4.hatten.html)
illustrates that rubato choices depend on phrase function and interpretation;
it supports preserving cadence shaping rather than applying independent timing
noise to each note.

`uv run python -m scripts.audit_musical_extensions` reproduces the 216 emitted
Lydian score cases (all characters, meters and forms) and 1,536 harmonic plans
(lengths 16–99, both mobile forms, all four behaviors). No failures remain.
The normal style verifier also passed 60 full Noire renders. The installed
interpreter reproduces the notes, pedals, complete clock, bars and performance
of all 74 current-version recordings; its 41 engine modules match the source.

Native controls were exercised with Lydian/6/8 and the saved Kontakt setup.
An arch completed and playback continued into a refrain. Audio-write and live
health events are saved in the install audit; Mood, Meter and Volume were
restored afterward. Five matched recordings differ in overall RMS by less than
1 dB; their 400 ms active-window dynamic ranges remain 12.7–22.4 dB. Those
measurements describe the recordings and do not grade their musical quality.

## Whole-piece repetition follow-up (2026-09-22)

The original melodic development selector remains, but it is no longer the only
repetition policy. Every realized phrase now passes through combined two-hand
texture memory, including questions, answers, retreats, releases, returns and
codas. Similarity ignores small expressive timing/velocity differences. A weak
support attack can be omitted or displaced by an eighth; sparse repeated material
can change voice balance without acquiring extra notes. Bass, melody pitches and
onsets, and final resolutions are retained. Already contrasting hands need no
extra change. See [ADR 0004](adr/0004-whole-piece-repetition.md) for research,
ownership, invariants and the limits of symbolic similarity.

Run `uv run python -m scripts.audit_whole_piece_repetition` for the 720-case
cross-mode score audit (including explicitly recorded baseline failures), and
`uv run python -m scripts.verify_whole_piece_repetition` for six matched full
before/after Noire recordings. The latter writes
`renders/astra/repetition/listening.html` with changed-section timestamps.
