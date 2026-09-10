# Coordinated repetition feedback — PP-3b68984f34aafcdb75709209

Source: exact archived piece resolved using collect_feedback --piece. Archive:
/Users/alex/Library/Application Support/Piano Player/Pieces/3b68984f34aafcdb75709209.json.
There are no stored timestamped notes for this reference at inspection time;
feedback is the user's conversation message: not enough repetition, preference
for small related variations, one layer remaining familiar while the other
moves, and more regular larger phrase groups.

Driving, developmental arch, B Dorian, 3/4, 64 bars, Coherence 1.0, 100.027s.
This differs in form and seed from the previously flagged refrain; it is not a
controlled before/after comparison of the same composition.

## Evidence

- 18.72–33.61s: five two-bar phrases form a ten-bar opening contrast. Its bass
  changes while later melodic continuations also change each phrase.
- 39.91–64.12s: melody continuation, bass/harmonic pattern and register changes
  coexist. The first two pairs of harmonies alternate i–ii and VII–i. At 52.06s
  the melody register rises while the next two-bar harmonic pattern changes.
- At 43.03s the retained head is B3–G-sharp3–A3, followed by A4–B4–B4. The same
  relative theme degree (-1) sounds as A3 in the protected head and A4 in its tail.
  Code restores head pitches from the opening but realizes the tail against a
  separate section register. That mismatch can exaggerate a small continuation
  into an octave-displaced new gesture. Partial answers exhibit it too.
- Section lengths are 6, 6, 10, 4, 19, 1, 6, 6, 6 bars. Most melodic phrases are
  two bars; the issue is not randomly alternating 3- and 5-bar phrases. Larger
  sections contain three or five two-bar units; the 19-bar build includes a
  one-bar approach to the one-bar apex.

## Revised direction, not another blanket novelty rule

The user wants recognizable recurrence with progression. A maximum identical
melody-run count is insufficient: unchanged melody over changing harmony can be
productive, and altered melody plus moving bass/register can lose continuity.
Use the earlier PP-29f1d38f6915630618bac75b and this track as complementary
acceptance cases, not opposing settings of a global novelty knob.

Recommended implementation:

1. Coordinate change over four-bar units. If bass/harmony materially changes,
   preserve most of the melodic rhythm/contour. If the bass cycle is stable,
   permit a small melodic continuation. Reserve simultaneous larger changes
   for deliberate transitions and climaxes.
2. Add smaller variants (one changed arrival, one brief neighbor, one rhythmic
   adjustment) and retain a whole recognizable phrase, not only its first three
   notes. Correct the canonical-head / section-tail register mismatch.
3. Prefer four-/eight-bar grouping in the body; allocate leftover duration to
   explicit introductions, transitions or closing extensions. Odd lengths are
   valid when purposeful, not inherently wrong.
4. Evaluate joint melody/bass recurrence and continuity, rather than rewarding
   ever-lower melodic duplication. High Coherence should strengthen continuity
   between adjacent phrases as well as preserve distant literal returns.

The classical sentence's presentation repeats a basic idea before continuing
it; irregular expansion can also be intentional. These support the distinction
between meaningful recurrence and uniform novelty, without imposing a classical
form on every generated track:
[Open Music Theory — sentence](https://openmusictheory.github.io/sentence.html),
[phrase expansion](https://viva.pressbooks.pub/openmusictheory/chapter/expansion-and-contraction/).

This entry records diagnosis and the revised design direction. No app retuning
was performed for this feedback yet.
# Implementation follow-up

The approved coordinated variation, whole-phrase edits/register correction and
regular grouping are implemented and installed. The corrected development keeps
a complete statement, changes one tail note, then retains that variant while
support and harmony develop. The accidental octave seam is removed. Verification
and matched original/corrected listening excerpts: [Coordinated variation](COORDINATED_VARIATION.md).
