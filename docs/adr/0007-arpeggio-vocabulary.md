# ADR 0007: Separate arpeggio order, register, rhythm and cycle

Date: 2026-09-22. Status: Implemented.

## Context

The first foreground implementation had three turning contours, a four-note
triad/octave pool, and a fresh start every bar. The user requested directional,
rolling, anchored and converging/diverging patterns as recognizable right-hand
ideas across characters and meters, with harmonic color where appropriate.

## Decision

`foreground.py` chooses a seeded piece-level signature with four independent
parts: chord-tone order, bounded cell register travel, rhythm, and cycle reset.
The signature remains the source of the phrase; variation moves whole cells
rather than wrapping individual indices into four pitches. Returns retain the
signature, adapting concrete pitches to their planned harmony. Phrase boundaries
restart the cycle; within phrases, cycles may continue across bars or restart
at each bar. Register travel continues across bar resets independently.

The palette has rising/falling three- and four-note cells, arches and valleys,
ascending and descending rolling cells, low/high anchors, a held upper anchor,
converging/diverging shapes, and a seeded irregular permutation that repeats.
Irregular patterns exclude purely ascending/descending permutations. Rhythm
can be even, a longer final landing, or a breath after the cell. Every original
pitch survives; a landing/breath adds time instead of dropping an endpoint.
Meter governs pulse accents and placement, not eligibility. Selected upper or
inner chord-tone positions can receive emphasis to suggest a slower strand.

Concrete realization uses a monotonically ordered, bounded chord-tone ladder.
A seeded color choice includes extensions already authorized by the harmonic
plan (currently sevenths), without inventing unplanned ninths or alterations.
The entire ladder is positioned together in MIDI 55–94; individual pitches are
not octave-folded. Held-top arpeggio variants retain a physical key hold while
lower notes move within the cell, releasing by the next harmonic bar. The
separate Held top note family retains its longer, cross-harmony behavior.

## Controls

Native and CLI Arpeggio shape: Auto, Rising, Falling, Wave, Rolling, Anchored,
Converging/diverging, Fixed irregular. The native preference is persisted,
resettable, part of the engine customization/cache identity, and displayed when
Right-hand idea is Auto or Arpeggios. In Auto right-hand mode it applies only
when an arpeggio piece is chosen. Playback reports the concrete contour, travel
and rhythm. Detailed variants remain automatic to keep the control compact.
Archived scores remain literal playback; this changes newly generated arpeggios.

## Verification

Tests inspect sounded contour directions, true held-note overlap, planned
sevenths, deterministic selection, all shape families, four-note cycles crossing
six-note bars, whole-cell register motion and rhythm retaining every cell pitch.
The dedicated audit spans seven shape families, six characters, four meters,
three seeds/modes/forms/lengths and control endpoints (504 scores). Audio uses
only the saved user-owned Kontakt Noire instrument. See
`docs/audit/arpeggio-patterns-*.json` for the latest run results.

## Research

[Ableton's arpeggiator reference](https://www.ableton.com/en/manual/live-midi-effect-reference/)
separates note ordering, transposition, rhythm and retrigger timing.
[Open Music Theory on sequences](https://viva.pressbooks.pub/openmusictheory/chapter/diatonic-sequences/)
describes repeated material transposed through a musical passage. The particular
piano constraints, contour examples and UI grouping here are project decisions.
