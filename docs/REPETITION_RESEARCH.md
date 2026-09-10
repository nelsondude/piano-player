# Repetition investigation — 10 September 2026

Exploration only. No application or generator changes were made for this work.
The user and their wife like the sound but often find pieces repetitive. This
is the listening evidence motivating the investigation; the measurements below
establish recurrence, not boredom. No new audio was rendered or perceptually
evaluated in this investigation. Recommendations remain listening hypotheses.

## Working conclusion

The strongest opportunity is to develop a short recognizable motif into a
longer, less mechanically predictable phrase. A motif can remain small while
its continuation, arrival, rhythm and context change. Longer motifs are one
option, but a longer copied loop will still sound like a copied loop.

The code currently protects more than a listener needs for recognition: it
preserves complete melodic phrases during substantial portions of development.
It also constructs every initial theme from the same hook–hook–tail grammar.
These are separate sources of predictability, within and potentially between pieces.

## Generator evidence

Relevant locations: `piano_player/ideas.py:create_theme`,
`piano_player/composition.py:_develop_sentences` and the phrase-realization and
canonical-pitch branches in `compose`; `scripts/audit_theme_identity.py:_objective_3`.

- `create_theme` chooses a three-note contour from six options and two onset
  intervals from eight options. It repeats that same hook four source beats
  later, then appends a short ending, occasionally with one additional note.
  There are many concrete tunes, but all use the same structural recipe.
- Complete development units force the phrase operation to `question`, then
  restore the canonical opening pitches (possibly an octave higher).
  Existing sequence/fragment/inversion operations therefore do not supply
  melodic development in these protected units.
- `_develop_sentences` applies to arch and refrain, not ground. Its first
  change is accompaniment density; register, harmony and pacing changes only
  arrive in subsequent units. Melody and onset rhythm remain fixed.
- The independent theme-identity audit explicitly treats changes to development
  melody rhythm or intervals as failures. This is an intentional design
  constraint worth reconsidering in a future experiment, not an accidental
  lack of available transformation functions.
- Lower Coherence cannot remove that development constraint. The existing
  musical-interest devices are intentionally sparse and avoid full development
  units. They are unlikely to address a persistent phrase-level loop.

### Reproducible measurement

Run `uv run python -m scripts.audit_repetition`.
Results: `docs/audit/repetition-baseline.json`.

Fresh matrix: six characters × three blueprints × three meters × seeds
41/310/2401 = 162 pieces, all 48 bars with default customization and Coherence
0.7. Separately compare seed 41 across all six characters at Coherence 0/.7/1.
Read all available archived score JSON files without changing history.
Seventeen contain the required structure; ten lack it and are explicitly skipped.
The archive is an availability sample, not a random sample or a collection of
pieces labelled repetitive. Fresh sampling does not systematically cover moods,
textures or longer lengths.

Compare final emitted motif-note pitches and nominal onsets, including span
length. Transposed comparisons subtract the first pitch. Ignore performance
timing, dynamics, durations, pedal and accompaniment. Silent phrases do not
count. Duplicate counts mean occurrences beyond the first distinct signature,
not necessarily immediate repeats. Four-bar development comparisons exclude
incomplete tails; they are fixed windows, not inferred perceptual phrases.

| Sample | Complete adjacent development windows | Same pitches + onsets | Same contour + onsets | Same onsets |
|---|---:|---:|---:|---:|
| Fresh arch: 54 pieces | 54 | 54 | 54 | 54 |
| Fresh refrain: 54 pieces | 162 | 108 | 162 | 162 |
| Fresh ground: 54 pieces | 486 | 288 | 297 | 486 |
| Archived arch: 9 pieces | 34 | 24 | 34 | 34 |
| Archived ground: 8 pieces | 118 | 84 | 84 | 118 |

In all 18 Coherence comparisons the single pair of full development windows
remained identical in melody pitch/onset. This does not mean the entire scores
were identical across slider settings.

Manual check: flowing seed 41, 4/4, 48 bars, arch. Bars 25–28 and 29–32 repeat
the same melody over i–VI–iv–i. Each block itself contains two identical
two-bar melodic statements. The second block changes accompaniment policy.
That is a concrete structural recurrence, irrespective of its artistic value.

The two annotated archived pieces concern dissonance, not explicit boredom:
PP-eb5320d1655e9b4238a0c813 (72 bars) and
PP-f14b120fd827205653a14024 (96 bars). Both are Driving, 12/8, arch, Coherence 1.
Their complete development windows retain contour/onsets across all 4 and 6
adjacent comparisons respectively. The latter note describes the repeated
ending as displeasing. Fixing an unpleasant arrival and varying how often it
returns are related but distinct questions.

## Sheet music inspected

These are visual readings of publicly supplied publisher samples, not claims
about full recordings or unavailable later pages. Samples can establish a
technique exists; they cannot establish its frequency throughout an artist's
catalogue. No melodies were imported into the generator.

### Austin Farwell

Source: [official collection previews](https://www.halleonard.com/viewcloserlook.action?itemId=01448120).
Page numbers below are printed book pages; system means one horizontal row of music.

- **By the Seaside, p. 4.** The opening moves through rapid descending figures,
  longer notes and a right-hand rest before sustained figuration begins. Later
  systems retain recognizable repeating motion while changing bass patterns,
  dynamics and register. The last visible system introduces 5/4 and a ritardando.
  Lesson: contrast between kinds of activity, including stopping, can matter
  more than a new melody every few bars.
- **Deep Breaths, p. 10.** Repeated triplet figuration initially supplies
  continuity. Systems 3–4 replace it with a more linear eighth-note passage,
  a brief chordal thickening, changing meters (5/4, 4/4, 3/4), and a rest;
  triplets resume at a lower register under Più mosso. Lesson: establish a
  texture, depart from it, then make its return an event.
- **New Home, p. 30.** The opening repeatedly combines held melodic notes
  with short endings over bass-and-chord accompaniment in 3/4. A ritardando
  and fermata articulate an arrival. System 4 begins 4/4, with fuller
  right-hand chords and a changed rhythmic surface. Lesson: literal repetition
  can be substantial; the later change in texture and timing supplies contrast.

Direct sample images:
[By the Seaside](https://s3.amazonaws.com/halleonard-closerlook/01448120/01448120_Page-3z.jpg),
[Deep Breaths](https://s3.amazonaws.com/halleonard-closerlook/01448120/01448120_Page-4z.jpg),
[New Home](https://s3.amazonaws.com/halleonard-closerlook/01448120/01448120_Page-5z.jpg).

### Ludovico Einaudi

Source: [Islands publisher previews](https://www.halleonard.com/viewcloserlook.action?itemId=14041655).

- **I Giorni, p. 6.** Recurring left-hand arpeggios support longer held melody
  tones. Several intervening bars withdraw the accompaniment while the melody
  rests and enters with short pickups. Those entries vary in length and contour.
  Lesson: familiar accompaniment can coexist with changing melodic entrances
  and breaths; the whole texture need not reset together.
- **Divenire, p. 34.** The visible opening uses sustained melodic notes over
  nearly continuous sixteenth-note accompaniment in 6/8. Bass movement and
  changes within the repeating figuration provide motion; the melodic line
  takes longer to unfold. This is evidence against requiring long or
  note-dense motifs, and against banning repeating accompaniment.
- **L’Origine Nascosta, p. 88.** The first four bars share short statements
  ending at fermatas, with altered beginnings. Subsequent music introduces
  quicker figures, ties and a more continuous line. The last visible system
  withdraws the accompaniment and contains a 3/8 bar between 4/4 passages.
  Lesson: phrase endings and the timing of continuation are compositional
  material, not fixed punctuation applied to every idea.

Direct images:
[I Giorni](https://s3.amazonaws.com/halleonard-closerlook/14041655/14041655_Page-3z.jpg),
[Divenire](https://s3.amazonaws.com/halleonard-closerlook/14041655/14041655_Page-4z.jpg),
[L’Origine Nascosta](https://s3.amazonaws.com/halleonard-closerlook/14041655/14041655_Page-5z.jpg).

Source: [In a Time Lapse publisher previews](https://www.halleonard.com/viewcloserlook.action?itemId=14042305).

- **Corale, p. 6.** Sparse sustained voices unfold over many bars, with an
  upper voice added after the opening. Later 5/4 and 3/4 bars alter the time
  allowed to an arrival. Lesson: interest need not mean adding notes or speed.
- **Discovery at Night, p. 23.** Short repeated right-hand figures dominate
  the opening. At bars 8 and 10 the right hand leaves room for a left-hand
  connecting gesture. Bar 13 begins a contrasting, more sustained melodic
  presentation over active accompaniment. Lesson: a small interjection and
  an eventual transfer of musical roles can change what the listener follows.
- **Two Trees, p. 40.** Repeated opening gestures lead to accompaniment alone,
  then sparse melody, then a more active melodic line. Written first and second
  endings produce different outcomes from familiar material; later a 6/4 bar
  expands the timing. Lesson: repetition can have distinct destinations and
  evolving layers.

Direct images:
[Corale](https://s3.amazonaws.com/halleonard-closerlook/14042305/14042305_songpage1z.jpg),
[Discovery at Night](https://s3.amazonaws.com/halleonard-closerlook/14042305/14042305_songpage2z.jpg),
[Two Trees](https://s3.amazonaws.com/halleonard-closerlook/14042305/14042305_songpage3z.jpg).

The Una Mattina and standalone Divenire book preview links returned unavailable.
Divenire was inspected through Islands instead. No direct score analysis of
Una Mattina is claimed. Public samples are cached privately in
`.local/repetition-research/`; no complete paid scores were acquired.

## Composer and theory research

In his [Steinway interview](https://www.steinway.com/news/features/a-new-vision-ludovico-einaudi),
Einaudi describes starting with improvised material and discovering secondary
ideas while writing and playing it. He also reports alterations and
improvisation in his Spirio performances, including an improvised coda and
different tempos. This supports both developing related ideas and interpreting
returns flexibly; the printed score does not capture every performance choice.

In his [Brooklyn Rail interview](https://brooklynrail.org/2021/09/criticspage/LUDOVICO-EINAUDI-with-Francesca-Pietropaolo/),
he describes Seven Days Walking as revisiting a similar path with different
details and perspectives. Repetition itself is part of his intended experience.

[Open Music Theory's sentence discussion](https://openmusictheory.github.io/sentence.html)
distinguishes presenting an idea from continuing it: fragmentation, sequence,
and changes in rhythmic or harmonic activity can move toward a cadence.
Its [period discussion](https://openmusictheory.github.io/period.html) shows how
a returning beginning can lead to a different ending and stronger arrival.
Its [phrase-expansion examples](https://openmusictheory.github.io/internalExpansions.html)
show arrivals delayed or extended. These are useful mechanisms, not a demand
to make this software follow Classical sonata grammar.

## Three experiments with the highest expected return

These priorities are engineering/music judgments, not measured effect sizes.
Test independently before combining them. Keep the instrument, underlying
theme, overall duration and performance character matched where possible.

1. **Give a motif several related continuations.** Keep a recognizable head,
   but create a genuinely answering tail, an opening-out continuation and a
   shortened approach to an arrival. Choose by phrase purpose. Some exact
   returns should remain. Start by testing a changed second half of development
   against the current complete copied phrase. High expected value, moderate
   scope; directly addresses the measured constraint. A whole-phrase octave
   shift or a decorative extra note is not the same intervention.
2. **Vary phrase construction and closure.** Compare the current hook–hook–tail
   with a hook followed by a distinct answer, and with a line that continues
   across the expected boundary before settling. For the first experiment,
   redistribute the same total bars; no meter engine changes are necessary.
   Vary pickup, sustained arrival or breath only when it serves the phrase.
   This tests predictability within pieces and the shared grammar across pieces.
   High expected value, moderate scope. Merely stretching the source motif's
   timing does not create a longer musical thought.
3. **Make one middle passage perceptibly different, then earn the return.**
   Try melody withdrawal with a small answering voice, or a sustained melodic
   line over the familiar accompaniment. Let several coordinated changes serve
   one musical intent when appropriate. Moderate-to-high expected value and
   moderate scope. Test this especially where density-only changes are inaudible
   at sparse or saturated texture settings. A new contrast every cycle would
   become another formula; deliberate stability remains valuable.

Longer motifs are a secondary test within experiment 2: compare a genuinely
extended line with the same short motif developed over the same time span.
That separates motif length from time before the music repeats or closes.
Avoid starting with random mutations, more ornaments, universal bans on
repetition, mandatory mixed meters, more modulation or further humanization.
The existing sound is liked, and these would blur the causal comparison.

## How to decide whether an experiment helps

Use several themes spanning the characters the user actually hears, including
short and long pieces and both arch and ground. Render experimental versions
outside the app through the saved user-owned Noire instrument. First audition
complete phrases with their lead-in and arrival; then whole pieces, since a
locally attractive change may weaken the eventual return. Randomize A/B order
and compare at similar overall loudness while retaining expressive dynamics.

Ask the user and their wife independently: which version holds attention,
which retains a recognizable identity, where does it become predictable, and
does any new variation feel arbitrary or less soothing? Include an unchanged
repeat comparison to gauge preference consistency. Judge ordinary wins and
regressions across examples, not only the best showcase. Score recurrence
metrics help explain what changed; they do not select the musically best result.

The next useful evidence is these isolated listening comparisons, not an
application update. No claim that the recommendations improve sound is made
until that evidence exists.
