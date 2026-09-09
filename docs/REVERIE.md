# Reverie

Select **Reverie** under Character for warmer major-key melodies, alternating broken chords, phrase swells and more noticeable rubato. All music is newly composed from the seed; reference recordings and sheet music are not loaded by the player.

- **4/4 Steady:** a singing melody over alternating rippling figures. Motion grows through the middle of the piece.
- **3/4 Waltz:** bass followed by voiced chords on beats two and three in the opening and return; fuller broken chords in development.
- **12/8 Rolling:** compound pulses, retaining the same emotional shape.
- **Texture:** lower values leave more air; higher values add accompaniment and harmony beneath held melody notes.
- **Pace:** changes overall speed while retaining the phrase breathing.
- **Touch:** changes attack strength. Speaker volume remains separate.

Try Texture near the middle first. The app preserves your existing control settings when changing character.

## Musical design

The established story planner still supplies recognizable questions, answers, development, a sustained tonic climax, a quieter return and a final dominant-to-tonic cadence. Reverie adds a major scale with correctly labelled major/minor chords, original long-note/short-turn hooks, two alternating accompaniment shapes, and selective third/sixth voicings beneath the melody. A root-position dominant and melodic leading tone resolve into the tonic at the main crest; the crest holds that arrival rather than packing the theme into a fast flourish. Voicings avoid occupied keys and excessive hand spans.

Tempo and velocity share a seeded, tunable two-bar phrase envelope through **Expression**: lean into the phrase, swell, then relax. This is performance rubato over an explicit metrical score. It does not add hidden beats. Important phrase endings and the final coda broaden further. Natural uses roughly 11% ordinary phrase release; Expansive increases it, consistently across meters. See [EXPRESSION.md](EXPRESSION.md) for measured percentages. Fresh pedaling each bar and bounded accompaniment density keep repeated figures clear; extra melody harmony is reserved for occasional phrase landmarks at normal Texture. All characters now use the shared Expression performance layer; their composition grammars remain distinct.

## Reference evidence and limits

Representative selections from the supplied catalog:

- [New Home, official artist performance](https://www.youtube.com/watch?v=_IBj20ojJnU)
- [Evening Sky, official artist performance](https://www.youtube.com/watch?v=Svb7flfdDHg)
- [Authorized publisher previews](https://www.halleonard.com/viewcloserlook.action?itemId=01448120&name=the-austin-farwell-sheet-music-collectionthe-austin-farwell-sheet-music-collection), including New Home and By the Seaside.

The New Home preview shows a high sustained melody, waltz chord support, rubato and cadence breathing. By the Seaside shows flowing figures in both hands, substantial dynamic changes and returns to tempo. These informed generative behavior, not copied notes. Both previews also contain written meter changes; Reverie deliberately keeps the meter selected in the player, consistent with the earlier requirement for an unambiguous pulse.

Full recording measurements use the same onset/RMS feature extractor as generated audio. They measure density and dynamic range, not emotional similarity. Detected onset spacing combines written rhythm with performance timing; it must not be presented as an isolated measurement of rubato. Noire's timbre and the recordings' production also affect these measurements.

Local reference assets remain in ignored `.local/references/`. Verification output is in `docs/audit/reverie-renders.json`; generated WAV/MIDI/score files remain under ignored `renders/reverie/`. The user confirmed the stylistic direction, then identified crowding and a jarring, unresolved crest. The clarity and cadence revisions address both. Audition samples now include the complete ending rather than cutting off at the climax; the user confirmed the revised result sounds good.

## Reproduce

```sh
uv run python -m piano_player render --style reverie --seed 2102 --bars 48 --meter 3/4 --output renders/reverie-example
uv run python -m scripts.verify_reverie
uv run python -m unittest discover -s tests
```

Final technical checkpoint: 92 tests and 30 distinct real Kontakt renders pass (10 seeds in each meter). See `docs/audit/reverie-reference-comparison.json` for reference measurements and `docs/audit/reverie-clarity.json` for the controlled clarity experiment.
