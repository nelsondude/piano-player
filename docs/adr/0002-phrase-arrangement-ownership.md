# ADR 0002: Plan phrase arrangement before realizing either hand

Date: 2026-09-12. Status: Accepted and implemented.

## Context

Accompaniment expansion did not sufficiently change perceptible melody. Separate
right-hand embellishment after accompaniment scattered musical choices and
required posthoc left-hand deletion. The user requested planner architecture.

## Decision

The arrangement module owns gesture vocabulary, contextual selection, protected
phrases and which hand carries motion. Its interface returns frozen plans after
harmonic planning and variation coordination, before note realization. Harmony
remains immutable and motif generation owns thematic anchors.

The left-hand realizer consumes activity policy before emitting complete attack
groups. The right-hand realizer consumes gesture recipes and chord members,
choosing bounded voicings and emitting tagged foreground notes. Realizers make
no random style choices. Performance and final voicing safety remain shared.
Selected, emitted and unavailable gestures are recorded separately.

The arrangement realization interface determines foreground feasibility before
the left-hand realizer emits its attack groups. If an active figure cannot be
voiced, full accompaniment remains. Theme generation and arrangement share one
effective-recall predicate, including developmental literalness and continuing
episode exceptions. Concurrent phrase-crest annotations carry gesture identity
through the development/release seam; this planner does not recreate an apex.

## Extension rules

Add contextual vocabulary in arrangement.py and deterministic realization in
melodic_vocabulary.py. Do not scatter seed-dependent selection into composition,
expression or MIDI output. Harmonic substitutions belong in the harmonic planner
under ADR 0001. Full foreground audits complement motif-anchor identity tests.
Archived scores remain replay artifacts, never silently regenerated.
