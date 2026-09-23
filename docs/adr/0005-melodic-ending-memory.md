# ADR 0005: Melodic endings need independent memory

Date: 2026-09-22. Status: Implemented.

## Evidence

User reports opening phrases of PP-87dfcd15cb55815491f8c4a4 ending the same,
after several attempts to improve repetition. The archived performance contains
the current whole-texture policy, so this is not a stale engine. Its first four
six-note melodies have identical pitches and onsets: C–B-flat–D–D–D–E. Starts
are 0, 2.432448, 4.919336 and 7.389615 seconds. The texture policy retains the
second phrase because harmony differs, misses the third at similarity .8235,
and changes only accompaniment in the fourth. All four melodic endings survive.
The current generator exactly reproduces the archived notes with the new ending
stage disabled. A regression at the final compose seam fails before the fix.

## Decision

`phrase_endings.py` owns independent recent memory of melodic closing contours,
realized after meter mapping and before optional voices/arrangement. It examines
all actual melodic phrases, normalizes their last three pitches to the arrival,
and recognizes transposed repetitions independently of accompaniment. No seed,
style, song reference, tonic, or fixed section length receives a special case.
A four-phrase horizon is an explicit heuristic, not a perceptual model.

Keep the thematic head. When a recently heard ending recurs, choose a bounded
chord-tone approach. Interior open phrases can instead choose another destination
from the already planned harmony. Closed answers and structural cadences retain
their arrival pitch. Literal recalls and fragments too short to have an independent
tail keep their existing contract. Candidate generation bounds register and leaps,
rejects occupied melodic keys, and avoids immediately repeating the prior contour.
Prefer less-used feasible contours; seeded tie-breaking is deterministic. Do not
invent harmony, add notes, change meter, or rely on accompaniment changes to claim
that the melodic ending has changed. Optional voices are realized afterward so
they can respond to the actual melody; ordinary final guards remain authoritative.

The existing whole-texture stage remains responsible for combined accompaniment
repetition. It no longer substitutes for assessing a perceptually prominent layer.
Expression was a secondary hypothesis: phrase swells can reinforce repetition,
but the archived pitch/onset identity already reproduced the complaint without
requiring a timing change. Do not introduce unrelated expression changes here.

## Research

[OMT's period](https://openmusictheory.github.io/period.html) distinguishes a
recognizable basic idea from the contrasting material and different cadential
strengths that follow it. [OMT's sentence](https://openmusictheory.github.io/sentence)
discusses repetition followed by continuation toward a cadence. These support
preserving an opening identity without making every tail and destination invariant.
They do not prescribe the implementation's thresholds, horizon, or candidate ranks.

## Validation and limits

Test emitted melodic tails, not merely decision counts, note safety or changed
accompaniment. Retain the exact reported seed/settings as a regression case and
also audit independent seeds across modes, styles, meters and forms. Render the
actual archived score as Before, with a separate revised performance as After;
never rewrite saved history under its original reference.

This is bounded chord-tone melodic variation, not a guarantee against all perceived
repetition. Rhythm-only monotony, phrase-length regularity and literal formal recalls
remain distinct concerns. Musical preference requires listening to the comparisons.

The independent crest regression exposed an additional role constraint: a
continuation across the crest must retain its destination and cannot acquire a
new tonic stopping point. `crest_window` now protects that forward-moving goal,
even when the local cadence label is `continue`. This applies across styles and
meters, not only to the reported opening. The existing crest regression failed
before the constraint and passes afterward.

A second independent regression (Spacious, seed 9, 32 bars) showed that backward
memory alone can erase precomposed development: changing an earlier A ending to B
made all later B endings identical. Candidate selection now checks the next
unmodified phrase and rejects replacing an existing A -> B contrast with B -> B.
The final-score theme-identity audit reproduces the failure without this guard;
a dedicated regression now preserves the authored development.
