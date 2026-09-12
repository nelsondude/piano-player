# Melodic vocabulary and coordinated arrangement

This revision applies arpeggios, voiced melody and hybrids to the right hand,
preserving thematic anchors while making intervening motion audible. Figures
have foreground velocity and remain available at low accompaniment Texture.

## Research

[Pianote: Beautiful Piano Chord Patterns](https://www.pianote.com/blog/beautiful-chord-patterns/)
explicitly teaches high-register right-hand broken chords over left-hand roots,
inversions and transfer between hands. Revisited September 12, 2026. Apply
rising/falling/turning figures and upper rocking to the planned harmony.

The earlier [research map](PHRASE_VARIETY.md) includes arpeggios and tenths,
Alberti bass, and directly inspected pages 1 and 3 of the official Tony Anderson
*Butterflies* score. Its held voices and active figures inform complementary
hand activity; no reference melody is copied. Open Music Theory's sentence
principles support developing continuation around an identifiable idea.

[Open Music Theory: embellishing tones](https://viva.pressbooks.pub/openmusictheory/chapter/embellishing-tones/)
and [Iowa State: embellishing tones](https://iastate.pressbooks.pub/comprehensivemusicianship/chapter/7-3-embellishing-tones-tutorial/)
describe stepwise passing/neighbor motion, including chromatic neighbors.
Search excerpts were accessible; direct pages returned 403 this session.
Our bounded application is a short non-diatonic lower approach resolving up
a semitone onto a chord member, with the preceding voice released and pedal
cleared through the approach. The exact selection/pedal policy is our decision.

## Architecture and vocabulary

`arrangement.plan_arrangement` consumes resolved form and immutable harmony,
returning frozen `ArrangementPlan` / `PhraseArrangement` values before notes
are emitted. Each phrase owns its gesture, moving hand and reason. The plan
records accompaniment and exact bar coverage; it never substitutes chords.
Refrains and effective literal developmental recalls recover home vocabulary;
episodes use a contrasting family. Protected
arrival phrases retain their original voice.

`arrangement.realize_arrangement` resolves right-hand feasibility first, then
allocates accompaniment. A bar without emitted figuration keeps its full
left-hand pattern. The shared effective-recall rule is used by both theme
generation and arrangement, preventing disagreement about literal returns.
Planned repedals are resolved before either hand checks feasibility. Otherwise
the right hand could mistakenly treat a preceding note as still sustained,
silencing a figure in one refrain but not another. Added chromatic dry windows
retain those harmonic lifts.

`patterns.realize_patterns` consumes hand activity, thinning complete arpeggio
attacks before voicing when the right hand is active. Chordal and waltz patterns
keep their characteristic attacks. `melodic_vocabulary` contains deterministic
realization with no random musical selection. Expression uses one clock; final
voicing safety treats new figures as foreground. Metadata distinguishes chosen
from emitted gestures and records when no compatible space/voicing exists.

Nine recipes: rising, falling and turning arpeggios; upper rocking; paired
voices; chord melody; chord unfolding; arpeggio settling into chord; chromatic
approach. Register and collision limits can shorten a figure. Selected recipe
counts alone do not establish audible variety or musical quality.

## Verification

The new tests inspect immutable planning, preserved harmony/anchors, actual
emission, hand reach, sustain safety and chromatic resolution. Matched Noire
recordings compare the preceding generator against this arrangement revision.
Generated audio and instrument state remain private and uncommitted.

Eight new contract tests pass. A 144-piece audit covers all characters, meters,
forms, four modes and Texture endpoints, with zero safety failures, sustained
support clashes or sustained foreground semitone clashes. All nine recipes
appear in actual note output. The last combined full suite before the final
recall/fallback improvements passed 211 tests; the coordinating climax task owns
the final combined test/build/install pass.

Matched full Noire recordings (same seed, controls, harmony and structural
melody; before disables only this vocabulary revision):

| Example | Before | After |
|---|---|---|
| Right-hand arpeggios | [Listen](../renders/melodic-vocabulary/arpeggios-before.wav) | [Listen](../renders/melodic-vocabulary/arpeggios-after.wav) |
| Arpeggio/chord hybrid | [Listen](../renders/melodic-vocabulary/hybrid-before.wav) | [Listen](../renders/melodic-vocabulary/hybrid-after.wav) |
| Chord melody | [Listen](../renders/melodic-vocabulary/chord-melody-before.wav) | [Listen](../renders/melodic-vocabulary/chord-melody-after.wav) |
| Chromatic approaches | [Listen](../renders/melodic-vocabulary/chromatic-before.wav) | [Listen](../renders/melodic-vocabulary/chromatic-after.wav) |

## Listening feedback

September 12, 2026: after the inline right-hand arpeggio after-example was shared,
the user said “sounds pretty good to me”. This is positive listening evidence
for that example and direction, not a verdict on every gesture or generated
piece. Retain perceptible foreground motion and the contextual hand coordination.
