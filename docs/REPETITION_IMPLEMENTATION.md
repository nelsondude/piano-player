# Reducing repetition — implementation and verification

## Plan approved by the user, 10 September 2026

Implement the highest-impact findings from REPETITION_RESEARCH.md with shared,
deterministic composition rules. Keep recognizable returns and each blueprint's
identity. Do not add user controls, a substitute instrument, reference melodies,
or unrelated architectural work.

1. Expand the small phrase vocabulary: recognizable heads with distinct,
   purposeful continuations and more than one opening construction.
2. Apply melodic and rhythmic development across arch, refrain and ground.
   Preserve essential literal recalls and the ground's harmonic cycle.
3. Replace tests that require an unchanged development melody with independent
   sounded-note checks for identity, variation and safety. Check representative
   short, long and odd forms across every character, meter and mode.
4. Compare recurrence against the saved baseline, render real Noire audio,
   review integration and install the verified engine.

The orchestrator owns integration and audio. Three bounded Luna subtasks own
composition, independent test adaptation, and the broad score matrix. Files
edited before this task remain separate from the composition work.

## Evidence and interpretation

Baseline research: docs/audit/repetition-baseline.json. This is preserved;
scripts/audit_repetition.py now defaults to repetition-current.json so running
it cannot silently overwrite the baseline. Six before scores and their Noire
renders are stored privately in renders/repetition/before, spanning all six
characters, three blueprints and three meters, including one 96-bar piece.

The audio and score checks establish correct execution and actual variation.
They cannot establish that listeners prefer the new music. Full pieces and
matched development excerpts will support that listening judgment.

## Implemented policy

Themes now choose deterministically among three opening constructions, including
an echo and two through-going continuations. All keep the short identifying head
and tonic arrival. Four related development continuations vary onset patterns,
note counts and closure; they are scheduled across phrases rather than chosen as
independent random embellishments. Declared hook length protects identity even
when an opening no longer repeats its head.

Arch, refrain and ground use the same continuation policy. Essential literal
recalls remain; development no longer forces every later recall to copy the
entire melody. Ground retains its harmonic cycle and existing register and
accompaniment trajectory. Coherence still controls resemblance without freezing
all development rhythms. No new settings are required. New generations change;
saved scores remain their own replay source.

Two integration fixes preserve existing controls: Reverie's supporting-note
eligibility accounts for Pace scaling, and foreground balancing includes tonal
support so a sparse melody remains audible above it.

## Score and regression evidence

- Full Python suite: 150 tests passed. Native Swift typecheck passed.
- Independent identity audit: 324 pieces, 441 development transitions passed.
- Broad 864-case matrix: 861 strict passes, zero new failing cases. Three existing
  sparse Reverie/major/ground characteristic-colour failures remain; see
  repetition-matrix-baseline.json and repetition-matrix.json.
- An additional 972-piece, three-seed identity sweep reports 108 return-register
  failures in 54 Reverie seed-1 cases. Re-running the same objective against the
  original engine at eec86e2595a9c344b0a7a4d8d9878bb8c917c2f5 reproduces all 108.
  These are an existing apex/return register limitation, not a clean audit pass;
  evidence is repetition-return-baseline.json.

The fixed 162-score recurrence comparison gives:

| Blueprint | Identical adjacent development rhythms, before → after | Exact duplicate phrases, before → after |
|---|---:|---:|
| Arch | 54/54 → 0/54 | 381 → 332 |
| Refrain | 162/162 → 0/162 | 672 → 519 |
| Ground | 486/486 → 0/486 | 615 → 216 |

These counts include only the audit's defined windows, not every musical repeat.
Required thematic returns continue to pass their identity checks. A lower count
is evidence of variation, not a target to drive indiscriminately to zero.

## Matched Noire listening comparisons

Both versions use the saved instrument state and original expressive dynamics.
Excerpts cover the same bars; neither version is loudness-normalized.

| Character and form | Before | After |
|---|---|---|
| driving-developmental_arch | [Before](/Users/alex/Documents/ChatGPT/piano-player/renders/repetition/before/driving-developmental_arch-development.wav) | [After](/Users/alex/Documents/ChatGPT/piano-player/renders/repetition/after/driving-developmental_arch-development.wav) |
| flowing-developmental_arch | [Before](/Users/alex/Documents/ChatGPT/piano-player/renders/repetition/before/flowing-developmental_arch-development.wav) | [After](/Users/alex/Documents/ChatGPT/piano-player/renders/repetition/after/flowing-developmental_arch-development.wav) |
| lyrical-ground | [Before](/Users/alex/Documents/ChatGPT/piano-player/renders/repetition/before/lyrical-ground-development.wav) | [After](/Users/alex/Documents/ChatGPT/piano-player/renders/repetition/after/lyrical-ground-development.wav) |
| reverie-ground | [Before](/Users/alex/Documents/ChatGPT/piano-player/renders/repetition/before/reverie-ground-development.wav) | [After](/Users/alex/Documents/ChatGPT/piano-player/renders/repetition/after/reverie-ground-development.wav) |
| spacious-refrain | [Before](/Users/alex/Documents/ChatGPT/piano-player/renders/repetition/before/spacious-refrain-development.wav) | [After](/Users/alex/Documents/ChatGPT/piano-player/renders/repetition/after/spacious-refrain-development.wav) |
| unfolding-refrain | [Before](/Users/alex/Documents/ChatGPT/piano-player/renders/repetition/before/unfolding-refrain-development.wav) | [After](/Users/alex/Documents/ChatGPT/piano-player/renders/repetition/after/unfolding-refrain-development.wav) |

Full scores, WAVs and render reports are alongside each excerpt.
The listening manifest records score hashes, audio checks and excerpt timing:
docs/audit/repetition-listening.json.

## Final audio and installation verification

60 character renders and 204 Coherence/length renders passed all existing audio
checks, alongside the 12 full before/after renders. The Coherence gate verifies
unique audio and scores within each character/setting and sounding full phrase
returns at medium/high Coherence. Eighteen opening/build/return excerpts were
also extracted and checked. Noire's state hash remained unchanged. These are
render and score validations; no subjective listening preference is claimed.

`./player --build-only` completed successfully. All 23 installed Python modules
match the workspace in `/Applications/Piano Player.app`. Restart an already-open
app to load the new engine for newly generated tracks. No commit was made.
The compact final evidence and installed source hashes are in
`docs/audit/repetition-verification.json`.
