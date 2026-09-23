# Feedback: PP-dbdd55a63b4ea6627c17a8e6

The exact archived score and attached user note were resolved with
`scripts.collect_feedback --piece PP-dbdd55a63b4ea6627c17a8e6`.
At 61.858 seconds: “song sounds way too major for some reason”. Rating unmarked;
this is one specific listening judgment, not a universal ban on major chords.

## Evidence

Seed 1872011973, E minor, Driving, Refrain, 96 bars, 12/8, coherence 1;
Pace/Texture/Touch/Expression 1, right-hand Arpeggios. Archived foreground v1.
The opening notes E–G–B are a correct minor triad. The feedback window follows
repeated C-major figures and a G-major figure. Across the score, harmony is
35 i, 15 iv, 26 VI, 4 III and 16 V7 bars. All those chords are valid in minor;
scale membership alone does not establish which center listeners perceive.
[Open Music Theory](https://viva.pressbooks.pub/openmusictheory/chapter/minor-scales/)
explains the shared key signatures of relative major/minor and the role of tonic.

Three hypotheses were checked: harmonic weighting, register emphasis, and
arpeggio recall corruption. The archived VI melody averages MIDI 78 versus
71.9 for i, giving the major color a higher register. Its legacy recalled iv
figure loses its A root through per-note canonical substitution. The preceding
arpeggio-v2 work already removes that substitution and changes register handling;
a separate integration regression now verifies recalled iv contains its triad.
These old defects are not reintroduced or simulated as the current engine.

The remaining issue reproduces with current arpeggios: the slow departure
planner stretches only the first two entries of a four-chord recipe. For this
behavior, i–VI–iv–i becomes i–i–VI–VI, repeatedly discarding iv. That harmonic
weighting affects all foreground families, not only arpeggios.

## Change

A dedicated presentation recipe now supplies slow minor statements: i/iv,
reversed for descending/rocking behavior. The wider departure, continuation,
arrival and cadence vocabularies retain III/VI/V7. Other modes retain their
established palettes: this feedback does not justify changing their intended
major/modal colors. The policy belongs to harmonic planning, without any
reference-ID, seed, character or meter condition. Harmonic plan version is 6.

The exact-settings controlled regeneration changes 16 VI bars into iv:
35 i, 31 iv, 10 VI, 4 III, 16 V7. Tonics, later major contrasts and dominant
cadences remain. This is a targeted tonal-balance improvement, not a claim
that all minor music must use this progression or sound sad.

## Verification

The source-settings regression fails before the change and passes afterward.
A 480-case comparison covers all five modes, four harmonic behaviors, six
characters, four meters and all four foreground families. Broad pre-existing
tonal diagnostics (including chromatic melody notes and missing colors with
Texture zero/pedal-only foregrounds) are recorded against the old planner;
they are not silently counted as regressions or erased. The required criteria
are the new presentation contract and no new structural/tonal diagnostic failures.
See tonal-presentation-scores.json for the final result.

Three full 96-bar Noire renders compare the exact archive, the current engine
with the previous presentation rule, and the fixed rule. All pass audio
validation. Excerpts use bars 28–43 around the annotated passage. Controlled
before/after retains the current arpeggio signature and performance settings;
the archive is separately identified because its old foreground version differs.
Audio/score/MIDI files remain in ignored renders/tonal-presentation. Archived
history, feedback, and plugin state are unchanged. Listening judgment remains
with the user; automated checks do not establish the perceived mode.
