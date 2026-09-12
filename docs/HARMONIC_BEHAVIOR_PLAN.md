# Connected harmonic behavior implementation

2026-09-12. User-authorized implementation, delegated to Luna agents.

## Outcome

New scores choose a mode-native harmonic behavior once and develop it through
the whole form. Opening, answer, development, release and return share musical
material. Variation across pieces must work with a fixed mode, character and
form. Saved scores remain exact replay artifacts.

## Work allocation

1. Harmonic trajectories (Luna): immutable behavior vocabulary, related
   section recipes, actual theme support, planned bass degrees, role-aware
   validation and planner tests. Start with question, rocking, descending and
   hovering families. Ground retains its explicit invariant.
2. Session variety (Luna): bounded previous-behavior memory for smooth and
   shuffle playback, old-score compatibility and actual boundary harmony.
3. Independent verification (Luna): baseline scores, within-mode section
   fingerprints, emitted bass/rhythm comparisons, score matrix and owned-Noire
   render comparisons.
4. Integration (parent): pass theme requirements to harmony, consume planned
   bass before variation/arrangement, propagate memory through desktop and CLI,
   investigate regression failures, document contracts and verify installation.

## Ownership and contracts

Harmony remains the sole owner of chords and resolves related phrase material
and bass intent before freezing its result. Arrangement owns hand activity and
gesture selection; performance changes timing/touch, not harmonic decisions.
No post-planner chord substitutions or universal progression converted across
scales. Each mode has authored material, characteristic color and its existing
explicit final resolution. Behavioral rules are compositional policies, not
universal claims about composers.

The planner receives the actual shaped theme. Its result includes a stable
behavior ID and a chord-member bass degree per bar. Recall retains compatible
source support. New sustained/rocking behavior receives bounded explicit checks;
existing failures must not be hidden by disabling coherence or support checks.

## Acceptance

- Deterministic plans; exact coverage and requested duration; valid bass support.
- Several distinct openings and later-role sequences within every supported mode.
- Meaningful harmonic-rhythm and bass differences, not metadata-only variety.
- Recognizable thematic return and continuous development/release seam.
- Consecutive pieces avoid recently heard behavior despite changes of key.
- Existing meaningful regression suite and emitted-score safety checks pass.
- Full owned-Noire recordings cover all behaviors/modes; compare openings and
  complete trajectories. Automated safety is not a claim of listener preference.
- Source/render provenance and instrument state hash recorded; no generated
  audio or plugin state committed. Build/install only after settled-source checks.

## Scope

Use the existing four-bar harmonic planning units with varied local chord
durations and explicit compact forms. Beat-level chord changes, free phrase
lengths, modulation, melody-only openings and a general constraint solver are
future extensions, not necessary for this coherent first implementation.
