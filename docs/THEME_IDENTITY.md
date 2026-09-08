# Memorable themes

Each piece starts with a short original rhythmic hook and a question/answer shape. The same hook returns with the same rhythm and contour; the answering tail settles on tonic and leaves breathing room. Phrase endings have seeded variations, so a familiar grammar does not imply identical tunes.

During development, complete four-bar sentences retain their melodic identity. One structural element changes between sentences: accompaniment density, melodic octave, harmony, or pace. The concluding approach to the climax is a separate cadential transition. Normal player lengths include at least two complete development sentences; short CLI forms may omit that expansion.

After the climax, the opening phrase returns at its original pitches and score rhythm. This essential return remains even at low Coherence. The control governs extra callbacks, while expressive dynamics and timing keep repeated ideas from being mechanical.

Texture can deliberately hide an accompaniment-only change: Bare removes that voice, and fully filled patterns can saturate a density change. It does not alter the melody to compensate. Note articulation, velocity shading and rubato still vary with the story; the one-axis rule concerns structural development, not identical MIDI performance.

Verification uses actual emitted notes, not operation labels. Run `uv run python -m scripts.audit_theme_identity` for the independent score audit and `uv run python -m scripts.verify_themes` for ten consecutive Noire renders per character. Reports and limits are in docs/audit/THEME_INDEPENDENT_REVIEW.md. Listening remains the test of emotional preference; score metrics establish identity and structure rather than a universal definition of beauty.
