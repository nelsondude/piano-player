# Active priorities

User authorized September 7: proceed through these priorities and build a minimal, performant macOS player with a small extensible codebase.

1. Refine cadences: intermediate harmonic arrivals in development, coordinated melody/phrasing, shorter prolonged dominant holds. Render complete buildup-plus-resolution samples and verify ten seeds per affected profile through Noire.
2. Improve long-session variety and transitions: avoid fixed character/key cycles, vary sensible piece lengths, retain reproducibility and related-key transitions. Check a long session plan and actual audio joins.
3. Build a thin native macOS player after the musical checkpoint: play/stop, character selection, volume, continuous generation, clear loading/playing/error state. Reuse Python composition/rendering in a separate process; keep UI responsive, stop cleanly, and verify actual playback. No web runtime or replacement piano.

Keep implementation and actual evidence in docs/DECISIONS.md. Prior positive user listening feedback establishes the baseline; the driving cadence criticism drives priority 1. ML training is not required for this scope.

The goal API supports status changes only, not objective editing. This file is the editable priority record. The current active goal covers musical impact and independent verification; the player priorities below are implemented.

## Implemented checkpoint

All three priorities have implementations and verification evidence: cadence revision (50 Noire renders), session planning (20 pieces / 52.6 minutes / 19 joins), and installed native macOS player (real playback, stop, warm restart, quit tested through Computer Use). See docs/audit/DESKTOP_CHECKPOINT.md and docs/DECISIONS.md. Additional listening refinements remain iterative; no ML training is needed for this delivered scope.

## Current refinement

Preserve the minimal native player architecture. Improve theme identity, development contrast and earned arrivals using the existing composer; verify ten real Noire renders per character and obtain an independent code/evidence audit before deploying the updated engine. No ML training or new UI framework is needed.

## Per-piece identity checkpoint

Diagnosed the existing identity weakness before proposing changes. Implemented a single persisted Coherence control through the native player and CLI, protected realized phrase returns and cadence harmony, and removed accidental phrase compression. Completed 56 tests, 170 real Noire renders, independent score review and native playback/preparation checks. See docs/COHERENCE.md and docs/audit/COHERENCE_REVIEW.md. The full objective is satisfied at the implementation and score/audio-verification level; artistic preference remains adjustable by ear.

## Personalization checkpoint

Implemented native Personalize disclosure with Pace, Texture, Touch and existing Coherence, visible control/character explanations, automatic persistence and reset. Preserved neutral score behavior, validated 100 Noire endpoint renders and three listening comparisons, and fixed host-gain overload for louder edited instruments (ten additional real renders/nine joins). Details and evidence: docs/PERSONALIZE.md and docs/DECISIONS.md. Further characters should add genuinely different musical grammar, rather than duplicate combinations of these controls.

## Live editing and musical detail checkpoint

Added sparse secondary replies, promptly resolving prepared suspensions and optional final ornaments with physical voicing constraints. Desktop now sends live MIDI/audio blocks through the same plugin whose editor can stay open; Play/Stop and editor visibility are independent. Prepared scores remain reusable after instrument changes. Verified 50 offline + ten editor-open live captures, 70 tests, two successive native live pieces with Kontakt open, and real output latency. See docs/MUSICAL_INTEREST.md, docs/INSTRUMENTS.md and docs/DECISIONS.md.

## Theme-first identity checkpoint

Implemented a repeated rhythmic hook, connected tonic answer, one-axis development sentences and a guaranteed quieter/lower post-climax homecoming. Independent emitted-note verification passes 5,400 scores; fifty distinct real Noire renders pass all checks; 80 tests pass. User independently preferred the revised matched Driving sample immediately. See docs/THEME_IDENTITY.md and docs/audit/THEME_INDEPENDENT_REVIEW.md for evidence and deliberate short-form/Texture exceptions.
