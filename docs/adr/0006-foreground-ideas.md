# ADR 0006: Let a right-hand pattern own the thematic phrase

Date: 2026-09-22. Status: Implemented.

## Context

Optional gesture insertion preserves every existing theme anchor and its held
space. That makes it useful for ornamentation, but insufficient when a recurring
arpeggio or voiced-chord shape is itself the musical idea. An upper pedal is a
further valid idea: continuity belongs to a held tone and the changing harmony.
The user explicitly requested these alternatives across all characters.

## Decision

Select a foreground family before harmonic planning. `foreground.py` owns its
source shape and native rhythmic events. The immutable harmonic plan continues
to own chords; concrete realization voices the pattern with its chord tones.
The phrase planner uses the existing operations, variation coordinator, returns,
and cadential landmarks. No random note-level choices enter realization.

Arpeggio events are primary `motif` notes, not optional filler. Chord motifs own
an upper line plus compact, audible right-hand chord partners. Pedal ideas select
a shared or well-supported upper pitch across a two-bar span and hold the MIDI
key through the harmonic pedal refresh. Conventional retreat, answer arrival,
and final cadence still have space to land.

Native positions and articulations survive the legacy meter bridge explicitly.
Six eighths in 3/4 and 6/8 have different felt-pulse accents. A 4/4 bar uses eight
eighths and 12/8 twelve; source contours continue on that rhythmic lattice.
Character still determines pacing, register, touch, expression and overall form.

The arrangement plan records the foreground family and allocates complementary
hand activity. Existing ornamentation and countermelody remain in the melodic
line family. Their slot-feasibility rules do not gate an explicitly composed
foreground pattern. The repetition layer can still vary support; the legacy
melodic-ending rewrite applies only to its melodic-line source grammar.

## Thematic contract

Melodic-line tests retain their exact head/answer/recall contracts. For the new
families, identity is the source contour/rhythm or voiced top-line shape; harmony
can revoice it. Literal recalls reuse compatible emitted pitches. A pedal idea
can keep one pitch while harmony supplies the development. Tests measure actual
foreground attacks, chord groups, held-note spans, developing material, cadences,
physical reach, key collisions and sustained semitone clashes. Requiring three
different pitches in every pedal idea would contradict its musical purpose.

## Controls and compatibility

A single persisted Right-hand idea choice offers Auto, Melodic line, Arpeggios,
Voiced chords and Held top note. Auto chooses a family per piece across all
characters, with a 4:3:2:1 weighting. UI and CLI default to Auto. Direct API calls
without the new setting retain the prior source; archived scores are replayed
without regeneration. Existing experimental pattern preference values migrate
to the corrected foreground control.

## Research context

[Open Music Theory: sentence](https://openmusictheory.github.io/sentence.html)
describes a recognizable basic idea followed by continuation and cadential
functions, including arpeggiation among conventional materials.
[Duane Shinn's right-hand lesson](https://playpiano.com/chords/piano-lesson-on-putting-arpeggios-under-the-right-hand-melody-notes-video)
demonstrates both blocked and broken chords in the right hand.
These support the vocabulary; the bounded implementation and control design
are project decisions. No existing tune is copied.
