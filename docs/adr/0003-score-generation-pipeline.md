# ADR 0003: Deepen score generation around typed planning phases

Date: 2026-09-12. Status: Accepted and implemented.

## Context

Score generation had stable section and phrase-role facts repeated as string
predicates across composition, harmony, arrangement, patterns, crest and
expression.  A shared mutable bar dictionary also made it easy for a later
phase to reinterpret or overwrite an earlier phase's intent.  The generator's
most important seam is the path from musical plan to emitted MIDI, so changes
there must preserve deterministic output and archived-score compatibility.

## Decision

Organize generation as explicit planning, phrase realization, performance-clock
mapping and score-finalization phases.  Planning values are frozen dataclasses
and tagged string-compatible values where a stable vocabulary matters:
sections, phrase roles, section relations, harmonic plans, arrangement plans,
phrases, notes and performance events.  The JSON-shaped public score remains
compatible; typed values are an internal seam and serialized metadata keeps its
existing string labels.

The private role-policy module owns the declarative section table, protected and
mobile-section predicates, and the finite phrase-role graph.  It does not own
chord selection, form allocation, gesture realization or instrument behavior.
ADR 0001 remains the authority for harmonic planning and ADR 0002 remains the
authority for phrase arrangement and hand coordination.  Adapters at MIDI and
test-recorder seams keep output concerns separate from musical planning.

Planning and phrase-intent phases expose immutable results; concrete realization
copies them into the legacy mutable JSON score only inside its private
implementation.  Finalization owns cross-voice safety and physical-span repair;
meter and expression may still normalize same-key durations immediately after
they remap time.  Seeded selection remains in its owning planner, so replacing
an implementation does not silently change deterministic score generation.

## Alternatives

- A graph database would add persistence and query machinery to a small,
  bounded phrase grammar whose useful graph is already explicit and in-memory.
- A dependency-injection framework would add configuration surface without a
  second production adapter at most seams.  Small protocols are appropriate
  only where there are two real adapters.
- Converting every helper into a class would make interfaces as large as their
  implementations.  Use value objects for phase contracts and keep local
  transformations as functions.

## Consequences and extension rules

New section or phrase-role facts belong in the role-policy table and its
contract tests.  New harmonic material belongs in harmony; new form capacity
belongs in form; new gesture vocabulary belongs in arrangement and deterministic
realization.  Do not add post-planner chord substitutions or seed-dependent
choices to expression, MIDI output or finalization.

Keep archived scores replayable and preserve their public JSON metadata.  A
change to planning or realization requires focused contract tests, the full
score/performance suite, deterministic-output checks and a real user-owned
instrument render before claiming an audio-safe release.  The role-policy
focused and integrated planner suites pass at this checkpoint; a fresh
real-instrument rerender remains a required final gate for any release that
changes emitted notes or performance.
