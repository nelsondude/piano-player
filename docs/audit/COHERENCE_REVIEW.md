# Coherence completion checkpoint

September 7, 2026. Diagnosis was delivered before proposing the implementation and is recorded in docs/DECISIONS.md. Persistent themes, phrase repetition and a fixed intra-piece tonic already existed. The identified weakness was realization obscuring identity, including chord snapping/register changes and unintended phrase compression.

## Current evidence

- 56 unit tests pass, including final pitch/onset recurrence, deterministic monotonic control decisions, cadence protection, desktop cache matching and 350 score cases across five characters and seven lengths (16–96 bars).
- 170 real Noire renders passed all audio/performance checks: ten sequential distinct seeds in each of five characters at 0, 0.7 and 1, plus two seeds per character at 16 and 96 bars. Audit: coherence-verification.json. Durations 36.84–421.26 seconds; highest peak 0.553; velocity standard deviation 8.89–11.71; structure/velocity correlation 0.591–0.778; microtiming standard deviation 6.38–8.73 ms; 27–97 pedal events. No clipping, missing audio, degenerate or repeated output within each style/control group.
- Every default/high rendered score has a later complete MIDI pitch/nominal-onset phrase match to its opening. All 170 saved rendered scores were recomposed and exactly equal the current source's output. This is not a claim of identical acoustics or a perceptual listening experiment.
- Independent sol review initially found late four-bar recalls and overwritten return cadences; both were corrected. Follow-up found no material score blocker. Its 100-seed/style review placed first development recalls around 35–50% through 48/96-bar forms, and checked 2,553 recalled developmental bar-start pitches against harmony without a mismatch.
- Native app rebuilt/installed, Swift typecheck passed. Computer Use verified persisted Coherence after restart, fresh preparation after AX adjustment, Play using the prepared seed, disabled musical controls while playing, Stop, and return to the default 0.7. The initial AX adjustment exposed a missing preparation callback; a 300 ms debounce in the value setter fixed it. Actual log: prepared seed 423164781 at coherence 0.8 became first_audio; subsequent continuous generations retained 0.8; restoring 0.7 produced fresh seed 1433436008. Installed Python files match source.

## Structural read, not a listening claim

For seed 310 at 0.7:

- Driving: the complete opening phrase returns at 31.1 seconds (bar 18 of 48) during renewed development, then again in the return. The repeat gives the climb an identifiable subject while dynamics and texture change. At 1, more sentences come home to that subject; this can feel more literal and may be too repetitive for some tastes.
- Spacious: the four-bar melody returns at 94.4 seconds (bar 23), before the apex, instead of waiting for the release. It preserves the spacious pacing and gives a listener more opportunity to connect the middle to the beginning.
- Unfolding: the phrase reappears at 76.0 seconds (bar 22) under a faster developing tempo. Its pitches and score rhythm are preserved, but the changed pace makes it a more energetic statement; this is intended development, not identical audio playback.

All remain in their original minor tonal center and end with a tonic coda. Emotional effectiveness remains a taste judgment. The implementation supplies recognizable material and an ear-adjustable control; these metrics do not establish that every piece is moving.

Full performances and opening/later-recall audition pairs are local under renders/coherence/0.7/{style}. The audition pair contains a short fade and gap between excerpts; use the complete piece to assess whether the return feels earned. No generated audio or plugin state is committed.
