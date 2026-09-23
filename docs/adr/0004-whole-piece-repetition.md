# ADR 0004: Assess repeated ideas across the whole two-hand texture

Date: 2026-09-22. Status: Implemented; validation recorded in DECISIONS.md.

## Context

The first varied-repetition implementation selected melodic tail variants only
in opening-out and development. Those sections had explicit sentence grammar,
but that implementation boundary was not a musical justification for ignoring
repetition in openings, answers, returns, or codas. A fixed motif over changing
support can already be varied; changing both hands indiscriminately loses identity.

## Decision

Keep structural melodic development in `repetition.py` and phrase realization.
Add `repetition_texture.py` as a deep arrangement-realization module with one
public entry point, `vary_repeated_texture(piece)`. It owns combined-texture
memory, feasible local techniques, deterministic selection and decision evidence.
All output paths call it after meter, foreground and accompaniment realization,
before expression and the existing sustain/physical guards. It requires actual
notes because planned gestures can be suppressed by feasibility gates. It does
not select chords, rewrite motif pitches, or implement a second performance clock.

Inspect successive two-bar ideas within every melodic phrase, including shorter
and odd-length tails; history persists across formal sections. Compare onset and
absolute pitch multisets separately for foreground and support. The lower of
the two Dice similarities must reach .84: neither dense hand can mask the other.
Ignore microtiming/velocity so routine humanization cannot count as new material.
The threshold and two-bar segmentation are engineering heuristics, not results
claimed from music cognition research. Different phrase alignment, articulation,
and subjective salience remain limits of this detector.

For a familiar combined texture, vary one available layer. Omit a complete weak
accompaniment attack while preserving its harmonic palette, or delay one weak
attack an eighth note within the bar, checking collision and occupancy. Preserve
bass and downbeats, motif pitches/onsets and final resolution. Permit at most
one structural intervention per melodic phrase. Quiet/protected sparse passages
use bounded balance changes to existing voices; do not fill their rests. If no
safe sounding voice can change, explicitly retain the foundation. Record every
assessment, matching source, technique and changed-note count in score metadata.

Grounds retain their bass cycle and thematic returns retain their actual melody.
A refrain's support contract now permits bounded weak-attack changes while
requiring the bass pulse, pitch-class palette and support family to recur. This
is an intentional requirement change, not an exemption keyed to metadata.

## Research and interpretation

- [Open Music Theory: sentence](https://openmusictheory.github.io/sentence.html)
  distinguishes presentation/repetition from continuation techniques. A basic
  idea remains recognizable through contour/rhythm despite variation.
- [Salley: developing variation](https://mtosmt.org/issues/mto.15.21.4/mto.15.21.4.salley.html)
  discusses continual reworking of an idea across a work. This supports extending
  the scope beyond a development section, not compulsory alteration of every note.
- [Noble: musical timelessness](https://mtosmt.org/issues/mto.18.24.3/mto.18.24.3.noble.php)
  discusses repetition in context, including which parameters repeat, temporal
  distance and frequency. This motivates combined-layer memory and preserving
  intentional ostinato identity.

The musical aim is familiar material with purposeful differences. Exact
repetition remains legitimate; no symbolic detector can guarantee a listener
will never find a passage repetitive. This vocabulary is deliberately bounded:
existing melodic transformations remain available in the developmental grammar,
while the whole-piece layer varies accompaniment and voice balance.
