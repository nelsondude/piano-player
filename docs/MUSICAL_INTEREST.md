# Musical interest devices — September 7, 2026

The composer now uses three small, deterministic gestures without changing the
theme or adding a control:

- Up to two two-note inner-voice answers may occupy long melody rests in the
  development, release, or changed return. They are omitted from literal theme
  recalls and from the retreat, apex, and coda.
- One dominant-to-tonic arrival may carry a prepared suspension when both sides
  of the cadence admit a playable right-hand register. The same pitch
  sounds late in the dominant bar, returns briefly over tonic, and resolves
  downward by one diatonic step within 0.58 beats. This is usually the release
  after the apex, so the crest releases rather than extending into a plateau.
- A seeded subset of endings receives one quiet upper-neighbor note before the
  existing final tonic. The canonical return and final resolution stay intact.

Selection is repeatable for a seed and intentionally sparse: no piece has more
than four inner-answer notes, one suspension, or one final neighbor. Device
roles are separate from `motif`, preserving exact recall pitch/onset tests.
Metadata lists devices per bar for score audits.

Verification: all 70 repository tests pass. These checks establish placement,
bounded use, stepwise suspension
resolution, deterministic output, exact motif recall, single-apex form,
same-key collision cleanup, and hand-span constraints. Fifty fresh-renderer
Noire renders (five styles, ten seeds each) also passed every standard audio
gate with distinct score and audio hashes; 39 of those pieces admitted a full
suspension, while the other 11 omitted it cleanly. An exhaustive 510-score
audit covers five styles, 16/48/96-bar forms, and both texture extremes, and
requires every simultaneous secondary/lead pairing to fit within 16 semitones.
See
`docs/audit/musical-interest-verification.json`. These checks do not establish
that the result sounds pleasing; that requires listening to the supplied audio.
