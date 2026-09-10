# Coherence and per-piece identity

The macOS player has one Coherence slider, remembered between launches. Higher settings favor recognizable returns of the opening phrase; lower settings allow more melodic transformation. Change it while stopped, then press Play. The new setting prepares silently after a brief pause in slider adjustments. Character and Coherence both participate in preparation matching, so a stale piece cannot play under a newly selected setting.

CLI comparison, holding the original theme and character constant:

```sh
./play render --seed 310 --style driving --coherence 0 --output renders/compare/exploratory
./play render --seed 310 --style driving --coherence 0.7 --output renders/compare/balanced
./play render --seed 310 --style driving --coherence 1 --output renders/compare/coherent
```

The default is 0.7. The slider selects discrete musical decisions, so neighboring values may produce the same score for a particular seed. The opening hook and its first post-climax homecoming are structural anchors at every setting. Coherence controls additional callbacks, particularly whether the release recalls the complete question or transforms it. Zero means more exploration between those anchors, not the absence of a recognizable tune.

Development preserves the complete phrase while permitting small melodic and rhythmic edits at every Coherence setting. When harmony changes, the current variant stays familiar; when the foundation stays stable, a tail edit can supply movement. High Coherence permits repeated melodies in a developing context. Even the minimum form reserves room for a full homecoming. See THEME_IDENTITY.md for the current theme grammar and independent audit.

All settings retain a fixed minor tonal center within a piece, intermediate arrivals and the final tonic coda. Related-key transitions happen between pieces. Coherence does not introduce modulation or remove the existing emotional arc.

Independent of the setting, short section endings now take the beginning of the theme at its original score pace instead of squeezing every note into a leftover bar. The explicit apex still intentionally compresses the theme.

## Earlier coherence checkpoint and iteration

`uv run python -m scripts.verify_coherence` renders ten seeds for each of five characters at 0, 0.7 and 1 through the saved Noire state, plus two seeds per character at the 16- and 96-bar extremes (170 renders total). It checks actual audio and records final-score phrase matches, rather than trusting theme labels. Local audio lives in `renders/coherence`; the compact audit is `docs/audit/coherence-verification.json`. Unit tests check complete pitch/score-rhythm recurrence, control monotonicity, deterministic identity and phrase timing.

A phrase match means the same MIDI pitches and nominal onset intervals after final score realization; it does not mean identical tempo, articulation, velocity, audio or emotional effect. Audio metrics establish functioning performance, not emotional impact. Compare the opening and later recall in the full piece: the intended effect is recognition with changed expressive context. The high setting may feel too literal for some tastes; adjust by ear.
