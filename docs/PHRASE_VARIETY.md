# Phrase and accompaniment variety

## Problem and design

The September 11 baseline had nine named accompaniment templates. Five characters
selected a fixed opening/development template from their style. Most opening
support was then reduced to one attack; Spacious also skipped intervening bars.
Each generated melody used a three-note head and a closely related answer near
the same position. Alternative meters quantized that support and renamed it to a
single meter label. More source permutations would not necessarily produce more
audible musical choices.

This revision adds **20 accompaniment templates in six families**, chosen as a
small palette per piece, and **six melodic phrase shapes** (the established
call/response plus five new continuations). Generic vocabulary is adapted into
original music, without loading any reference melody into the generator.

## Research and what it changes

Sources were read September 11, 2026. Teacher descriptions establish conventional
musical practice; they do not establish that every generated combination will be
beautiful. Exact rhythmic realizations, selection weights, and conservative
limits below are our arrangement decisions.

| Evidence | Useful principle | Application here |
|---|---|---|
| [Lisa Witt, 3 Essential Arpeggio Patterns](https://www.pianote.com/blog/3-essential-arpeggio-patterns/) | Triad ascent/return and I throot/fifth/octave figures support melodies; the latter avoids committing to a third. | Ordered triad waves and open figures, voiced from the current planned chord. |
| [Lisa Witt, Left-Hand Arpeggios](https://www.pianote.com/blog/left-hand-arpeggios/) | A tenth can replace/extend the octave; wide figures require releasing the bass finger. | Open tenths, with the actual major/minor third, and existing finger-release limits. Ninth/seventh colour is considered separately rather than added indiscriminately. |
| [Lisa Witt, Beautiful Piano Chord Patterns](https://www.pianote.com/blog/beautiful-chord-patterns/) | Inversions, low/middle/high rocking, Alberti ordering, and alternating dyads with single notes offer different textures. | Broken-chord, inverted-rock and alternating-chord families. Nearest voicings limit travel between adjacent harmonies. |
| [teoria, Alberti bass](https://www.teoria.com/en/reference/a/alberti.php) | Low/high/middle/high is a specific ordered figure. | Preserve the real pitch order instead of choosing each note's octave independently. |
| [Hal Leonard / Adam Perlmutter, arpeggio accompaniment](https://www.dummies.com/article/how-to-play-left-hand-accompaniment-patterns-on-the-piano-148114) | The same chord material has distinct quarter/eighth and triple-meter realizations. | Write accompaniment in the final meter; six eighths in 3/4 and twelve in 12/8 are not rounded versions of an eight-attack pattern. |
| [Davis Dorrough, 120 Left-Hand Piano Patterns](https://creativepianoteacher.com/120-left-hand-piano-patterns-and-how-to-use-them-in-your-teaching/) | Accompaniment is a broad vocabulary; root/fifth/octave and rolling chords are useful starting points. | Expand families rather than a single increasingly busy arpeggio. The gated 120-pattern download was not accessed or treated as inspected evidence. |
| [Open Music Theory, The sentence](https://openmusictheory.github.io/sentence.html) | Continuation may gain motion through fragmentation, sequence, or accelerated surface rhythm while preserving an identifiable idea. | Shape one seeded source phrase, then develop and recall it. Preserve the harmonic planner's arrivals and the existing one-layer variation schedule. |
| [Tony Anderson, official Butterflies score](https://static1.squarespace.com/static/5ba02ada3c3a5396180d0692/t/604a4b0724fefd55f0b50e0d/1615481607225/Butterflies%2BSonata%2B-%2BTony%2BAnderson.pdf) | Directly inspected pp. 1 and 3: held dyadic harmony and sustained melody in the opening; repeating triplet figures over sustained support around m. 10; an active inner ostinato beneath the upper line around m. 40; an exposed repeating eighth-note figure in 3/4 around m. 47. | Texture and the location of continuing motion can distinguish phrases. Use sustained, repeating, and combined textures; do not always have all motion stop when the lead breathes. These are structural observations, not a copied transcription. |
| [Lisa Witt, Hand Independence in 5 Days](https://www.pianote.com/blog/hand-independence-in-5-days/) | Waltz rhythm and chord shells can be distributed between hands. | A meter-specific bass-then-chord pattern; chord attacks occur on beats two and three in 3/4. |

The local project already contains the official Butterflies PDF and 14 previously
resolved store previews. Reused the actual score for notation-level evidence;
no additional downloads were needed. The previews are only excerpts, and several
references include strings. Onset detection cannot reliably determine exact
piano voicings, chord inversion, or full phrase form from those recordings.
The source score and previews stay private under `.local/reference-audio`.

## Implemented vocabulary and when to use it

Numbers below identify chord members, not scale runs. `8` repeats the root an
octave above, `10` is the chord's third above that octave, parentheses sound
together. Inverted figures use the ordered low/middle/high voices of the selected
inversion. The stable bass remains owned by the composition/harmonic plan.

| Family | Templates | Musical use |
|---|---|---|
| Open arpeggio | `open-rise` 1–5–8–10; `open-rock` 1–5–8–5; `open-tenth` 1–5–10–5; `open-wave` 1–5–8–10–8–5 | Spacious or singing material; wider motion without dense low chords. A slower pulse remains available. |
| Triad arpeggio | `triad-rise` 1–3–5–8; `triad-fall` 8–5–3–1; `triad-arch` 1–3–5–8–5–3 | Moving episodes and flowing characters. Ascent, descent and return change the perceived direction. |
| Broken chord | `alberti` low–high–middle–high; `inverted-rock` low–middle–high–middle; `upper-rock` emphasizes middle/high before returning low | An identifiable repeating pulse. Establish for several bars, then alter harmony or melody without simultaneously shuffling the figure. |
| Alternating chord | `bass-dyad`, `dyad-rock`, `split-chord`, `waltz-chord` | Alternate a single voice with a pair, complementary pairs, or bass/chord/chord. Stronger vertical/horizontal contrast than single-note arpeggios. |
| Chordal | `held-chord`, `pulsed-chord`, `offbeat-chord`, `rolled-chord` | Held or gently spread attacks suit quiet openings/releases; repeated and displaced attacks suit Driving and moving episodes. These are restrained original applications of standard chord articulation. |
| Hybrid | `chord-to-flow`, `flow-to-chord` | A sustained chord opens into moving notes, or a short arpeggio settles into a chord. Change texture within the bar instead of stacking two full accompaniments. |

The 20 entries are not 20 unrelated idioms. Directional variants deliberately
share a family. Rolled/held articulations and hybrid schedules are original
arrangements of conventional materials, not exact patterns lifted from a named
recording. Jazz rootless sevenths/upper structures, quartal planing, boogie,
stride, and tremolo were not added to the automatic mix: these need different
harmonic, register, or stylistic conditions from this intimate neoclassical brief.
Added ninths and suspensions can sound good, but extending every chord would
conflict with the existing melody/pedal constraints. Prepared suspensions and
inner replies already have dedicated, bounded policies.

## Selection and integration

- A deterministic seed/character/meter choice establishes home, contrasting
  moving, and release figures. Refrains recover home. Episodes can contrast it.
- Keep a pattern throughout a phrase. Inside development, switch it only when
  the existing coordinator gives accompaniment the changing layer; preserve
  the motif while harmony or register moves.
- Spacious stays at a slower accompaniment pulse. Unfolding begins slowly and
  opens into more motion. Driving can establish an ostinato or chord pulse at
  the beginning, at a lower velocity than the lead.
- Render complete native-meter figures. Legacy opening thinning no longer
  reduces the new vocabulary to one token note. Texture zero suppresses support;
  low values slow/thin whole attacks, high values add quiet chord partners.
- Chordal voices stay in ordered, bounded voicings. Planned chord members supply
  thirds/fifths in every mode, including diminished triads; no hardcoded major
  fifth is substituted for the actual harmony.
- Same-key support yields to the foreground. Existing pedal-aware semitone
  protection, release/hand-span cleanup, expression and real instrument rendering
  remain final safeguards. Repeated active figures refresh pedal each bar.
- Retreat, sustained climax, coda, and the immediate pre-climax breath retain
  their established sparse treatment. Additional variety does not erase arrivals.
- Scores record the palette, per-bar template/family/voicing, source phrase shape,
  and emitted note template. Old archived scores are played exactly as stored.

The melodic choices are call/response, a mostly connected line, an early answer,
a sustained song-like phrase, an insistent cell, and a gathering continuation.
All retain the same compact head and planned terminal arrival. A cadential answer
contracts earlier note values before its longer landing. Reverie's dedicated
melody grammar remains intact; it receives the accompaniment expansion.

## Verification

Use `uv run python -m unittest discover -s tests -q` and
`uv run python -m scripts.audit_phrase_patterns`. The new tests check actual
arpeggio pitch order, chord groups, native-meter bounds, every template through
composition in every meter, final key collisions/support clashes, and retained
phrase identity. The audit compares exact saved baseline scores where available
and measures emitted material rather than treating template names as success.

`uv run python -m scripts.verify_phrase_patterns` renders full pieces using the
saved user-owned Kontakt/Noire instrument, across characters, meters, forms,
modes and controls, plus exact before/after comparisons. Local listening files
and their reports live in `renders/phrase-variety`; no generated audio or plugin
state is committed. See `docs/audit/phrase-pattern-*.json` for final evidence.

These gates establish audible activity, distinct emitted choices, and technical
correctness. Listener preference remains unmeasured until the user hears the
result; do not infer an emotional-quality score from pattern counts.

### Final results and listening

Version 0.1.5 is installed. **203 tests pass; 103 complete Noire renders pass;
all 84 revised rendered scores reproduce exactly from the installed engine.**
The 864-case matrix has zero new regressions (three known sparse Reverie/major/
Ground colour failures remain). A separate 360-piece audit passes and exercises
every new template. These numbers establish coverage and correctness, not a
preference verdict. Live native playback also verified the new score and patterns.

Full paired recordings at the user's actual listening controls:

- [Archived current piece](../renders/phrase-variety/current-settings/current-before.wav)
- [Same seed/settings with the new generator](../renders/phrase-variety/current-settings/current-after-0.wav)

Additional full examples:

- [Flowing: inverted rocking to open arpeggios](../renders/phrase-variety/final/flowing-4-4-after.wav)
- [Driving: offbeat chords to chord-and-flow](../renders/phrase-variety/final/driving-4-4-after.wav)
- [Spacious: open arpeggios to alternating chord pairs](../renders/phrase-variety/final/spacious-4-4-after.wav)
- [Lyrical: waltz chords and inverted rocking](../renders/phrase-variety/final/lyrical-3-4-after.wav)

The current-settings comparison pins the tonic explicitly in both new generation
and installed verification; the original archived performance stays untouched.
Other matched baseline comparisons use the original implicit-tonic seed inputs.
These are different RNG paths and are recorded deliberately rather than claiming
an archived piece can always be regenerated simply from its resolved tonic.
