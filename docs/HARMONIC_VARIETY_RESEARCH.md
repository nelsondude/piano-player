# Recent harmonic similarity — 2026-09-12

Analysis only; no engine edits or installation. Evidence: audit/recent-harmony-history.json.

## Sample and limits

Snapshot of local Pieces/index.json, sorted by heard_at descending. 31 entries;
29 contain bar-level scores, two lack bars and are excluded. Main sample is the
latest 25 analyzable scores (23 September 12, two September 10). History records
last remembered time, including replay; this is not a random generator sample or
proof that every piece was heard to completion. Analysis uses saved chord labels
and emitted bass pitches, not a new acoustic transcription or listening test.

## Findings

First four bars, with each entry representing one bar:

| Opening | Count |
|---|---:|
| I I IV ♭VII (Mixolydian; stored label VII) | 9 |
| i i iv V7 (minor) | 6 |
| I I IV V7 (major) | 6 |
| i i IV IV (Dorian) | 3 |
| i i i i (Dorian refrain) | 1 |

Thus 21/25 follow the reported 1–4–5/7 route, 24/25 begin
1–1–4, and all 25 start on tonic. Bars 5–8 exactly repeat bars 1–4 in
21/25. Opening bass notes match chord roots in all four bars of all 25 scores.
24/25 use developmental_arch. The latest ten show eight 1–1–4–5/7 openings, one Dorian
1–1–4–4, and one tonic-only Dorian refrain.

There are 24 distinct complete Roman-numeral bar sequences among the 25.
Whole-score uniqueness therefore conceals strong opening similarity. All six
major pieces even share their first 16 chord labels. Key changes do not change
these relative harmonic routes.

## Cause

piano_player/harmony.py fixes question to (0,0,3,approach), with zero-based
degrees and approach 4 for major/minor, 3 for Dorian, 6 for Mixolydian.
The random family selection does not affect question. Two families per mode
supply mobile passages, while answer/release/return materials are also fixed
per mode. The existing generator has melodic and accompaniment variation that
cannot remove this harmonic bottleneck. Identical root bass reinforces it.

## Research

These sources document compositional approaches, not a statistical survey of
neoclassical chord usage. Here neoclassical means contemporary Richter/Arnalds
style; Reich is a relevant minimalist antecedent.

- Max Richter describes repetition as a way to revisit or suspend a moment.
  Repetition is a deliberate expressive resource within a piece.
  https://headphonecommute.com/2020/08/18/interview-with-max-richter/
- Ólafur Arnalds describes album-scale rises, repetitions and quieter spans,
  and treats instrumental sound as equally important as melody.
  https://www.timeout.com/barcelona/music/olafur-arnalds-interview
- Steve Reich's composer programme note explains Music for 18 Musicians as
  eleven opening chords, each expanded into a longer harmonic section.
  Harmonic duration itself becomes a structural variable.
  https://www.boosey.com/cr/music/Steve-Reich-Music-for-18-Musicians/548
- Reich describes beginning that work from chords instead of a melodic cell,
  and relates his thinking to a melody repeated above different bass notes.
  https://stevereich.com/from-new-york-to-vermont-conversation-with-steve-reich-rebecca-y-kim/

## Recommended experiment

Keep familiar, restrained harmony but author multiple genuinely different
opening behaviors. These are original design suggestions, not transcriptions
or claims about specific composers' progressions:

- Sustained tonic bass while upper notes evolve; a later first chord change.
- Two-chord rocking, such as i–VI, with unequal durations.
- Stepwise descending bass through inversions, such as Am–C/G–F–C/E.
- Begin away from tonic, such as F–C/E–Dm–Am, and discover home later.
- A melody-only beginning followed by harmony, where realization permits it.
- Retain the current question/cadential route as one option.

Choose a phrase-level harmonic identity that governs bass, chord durations,
arrival timing and continuation. Preserve it through thematic returns. Adding
isolated random chords would not establish this identity. A recent-history
constraint should compare transposition-independent opening roots, bass contour,
and chord durations, rather than seed or key alone. Harmonic family variety
should work even when the listener keeps a preferred character and form.

Priority: opening families and harmonic rhythm first, broader bass behavior
next, and optional color/modulation only after listening establishes a benefit.
Compare consecutive 20–30-second openings plus complete pieces with owned Noire;
check both variety across pieces and coherence within each. Do not claim a
perceptual improvement from unique-sequence counts alone.
