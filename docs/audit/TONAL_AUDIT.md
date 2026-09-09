# Local tonal audit of supplied references

September 9, 2026. This audit tests the assumption that the user's references
are predominantly minor. It analyzes only the local reference assets already
present in the workspace: full recordings for Austin Farwell's **New Home**
and **Evening Sky**, and 30-second store previews for the earlier reference
list. No reference audio or note data is used by the generator.

## Method and limits

`uv run python scripts/tonal_audit.py PATH...` decodes each local asset,
extracts harmonic CQT chroma, and ranks all 24 Krumhansl-Schmuckler
major/minor templates. It also repeats the ranking in 20-second windows.
The result is a tonal-centre candidate, **not** a transcription, a claim about
a full song from a preview, or a substitute for a published score. Mixed
production, shared relative-key pitch classes, modal writing, and a preview
that begins mid-piece reduce certainty. “Stable” below means whole-asset and
all available windows agreed with a material first/second margin; “ambiguous”
means they did not.

## Results

| Supplied piece | Local scope | Tonal candidate | Confidence / meaningful alternative |
|---|---|---|---|
| Austin Farwell — New Home | full 128.7s recording | **F major** | Stable: 7/7 windows; margin .181 |
| Austin Farwell — Evening Sky | full 131.9s recording | G major / B minor | Ambiguous: G major whole-file, B minor in 4/7 windows; competing tonal centres (G major and B minor are not relative keys) |
| Una Mattina — Ludovico Einaudi | 30.0s preview | **A minor** | Stable: 2/2; margin .308 |
| ICARUS — Tony Ann | 30.0s preview | **C minor** | Stable: 2/2; margin .109. Separately supported by the artist-linked score. |
| Breathtaker — SYML | 30.0s preview | **C minor** | Stable: 2/2; margin .186 |
| Autumn Days — Morunas | 30.0s preview | C minor | Stable windows but only moderate margin .101; E-flat major is the relative alternative |
| Space — French Fuse | 30.0s preview | A minor / C major / E minor | Ambiguous: split windows; margin .059 |
| Divenire — Ludovico Einaudi | 30.0s preview | G major / A minor / D major | Ambiguous: split windows; margin .082 |
| No6 Sol — Andreas Hauschild | 30.0s preview | **F-sharp major** | Stable: 2/2; margin .145 |
| Idea 15 — Gibran Alcocer | 30.0s preview | F-sharp minor / A major | Ambiguous: split windows; margin .064 |
| Arrival of the Birds — The Cinematic Orchestra | 30.0s preview | E-flat minor | Stable: 2/2; margin .105 |
| Butterflies (Piano Sonata) — Tony Anderson | 29.9s preview | E minor | Stable: 2/2; margin .213 |
| Experience — Ludovico Einaudi | 30.0s preview | F-sharp minor | Stable: 2/2; margin .160 |
| Melting — Evgeny Grinko | 30.0s preview | C-sharp minor / F-sharp minor | Indeterminate: margin .009 |
| Fireflies — Stephan Moccio | 30.0s preview | B-flat minor / C-sharp major | Indeterminate: split windows and margin .007 |
| Breathing — Jamie Duffy | 30.0s preview | E minor / G major | Ambiguous: same windows, but low margin .035 |

## Conclusion for the player

The premise “these references are all minor” is false. The locally supported
set includes clear major material (**New Home**, **No6 Sol**), minor material,
and several ambiguous tonal-centre cases. The present default player grammar is
almost entirely minor; its existing **Reverie** character supplies major
harmony, but automatic playback does not select it. The evidence supports a
future, deliberate expansion of automatic mode selection beyond minor—not a
blindly applied major/minor ratio, and not copying any reference progression.

Before changing default tonal behavior, validate candidate major and
minor/relative-mode grammars through the same original-theme, real-Noire, and
matched-listening process used for Reverie. The audit establishes reference
diversity; it does not establish a listener preference for a particular mode.
