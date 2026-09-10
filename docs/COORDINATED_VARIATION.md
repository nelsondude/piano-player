# Familiar ideas with coordinated development

This supersedes the blanket two-repeat limit introduced after PP-29f1d38f6915630618bac75b. The complementary feedback on PP-3b68984f34aafcdb75709209 showed that maximizing melodic novelty had gone too far.

## Implemented policy

1. **Coordinate four-bar units.** A changed harmonic cycle or register keeps the current melodic variant. With a stable foundation, the melody can make a small edit. Accompaniment and pacing retain their own planned turns. Ground retains its repeating bass cycle; refrain retains its A returns. All six characters use the shared policy.
2. **Keep the whole idea recognizable.** Continuations retain the note count and opening head, changing one tail pitch, onset or articulation. A moved onset may shorten the preceding note to avoid overlap. The head and tail use a common realized register in development and partial answers, fixing the accidental octave seam in PP3b.
3. **Use regular larger groups.** Normal arches allocate body sections in multiples of four bars. The three-bar approach plus one-bar apex completes a four-bar group. Refrain episodes and ground cycles use four-bar groups; surplus bars go into the closing extension. Compact 16/24-bar forms and some 32-bar arch roles retain two-bar exceptions because every narrative role cannot fit a full sentence.

This is coordinated source variation, not a promise that every sounded note is identical when harmony changes: strong arrivals still fit the local chord and expressive timing remains active. Nor is a repeated melody automatically a defect. The prior harmonic-context and semitone protection remain in place.

## Verification

- **169 tests pass.** Built and installed the app; all 24 installed Python modules match the workspace. All 20 revised rendered scores match the installed generator's source. Restart an already-open app to load it; archived pieces are not rewritten.
- **864 score cases:** all six characters, three forms, three meters, four modes and four length/control profiles (16, 48, 49, 96 bars). No new regressions. Three pre-existing sparse, 16-bar major Reverie ground cases still miss the characteristic-colour audit; they are recorded, not counted as passes.
- **324-piece theme audit:** 468 complete development transitions passed; 198 accompaniment transitions masked by extreme Texture settings were checked for other development.
- **216 independent sustain-aware voicing checks:** zero direct lead/optional-support semitone overlaps lasting at least 120 ms. This checks MIDI sustain, not acoustic decay or intentional melodic semitones.
- **22 full Kontakt Noire renders:** both archived originals, both corrected versions and 18 new examples covering all character/form combinations. All passed finite-audio, peak, timing and scheduled-note coverage checks. Peak range 0.122–0.532; every tested note-region quarter had complete audible coverage. Saved Noire state was unchanged.
- **108-piece independent familiarity audit passes:** compares adjacent four-bar units within the same passage using emitted melody and bass notes. Cross-section comparisons are excluded. The archived PP3b development loses continuity by this metric; the corrected version retains familiarity across both of its changing-bass comparisons.

Score/audio checks establish structure, continuity and functioning renders. They do not establish that every listener will prefer the balance. No universal novelty score is used as a musical quality gate.

## Listening comparisons

Each excerpt covers the first 16 bars of the affected passage, at original expressive dynamics without normalization. PP3b's development starts two bars earlier under the new allocation, so the excerpts match passage position rather than absolute time.

| Feedback | Original | Corrected |
|---|---|---|
| PP29: too repetitive, B episode | [Original](../renders/coordinated/29f1d38f6915630618bac75b-before-passage.wav) | [Corrected](../renders/coordinated/29f1d38f6915630618bac75b-after-passage.wav) |
| PP3b: insufficient continuity, development | [Original](../renders/coordinated/3b68984f34aafcdb75709209-before-passage.wav) | [Corrected](../renders/coordinated/3b68984f34aafcdb75709209-after-passage.wav) |

Reproducible evidence: `docs/audit/coordinated-matrix.json`, `coordinated-variation.json`, `coordinated-feedback.json`, `coordinated-voicing.json`, and `coordinated-audio.json`. Run `python -m scripts.verify_coordinated_audio` in the project environment to regenerate the audio suite; it requires the two saved before-score JSON files and the owned Noire installation. Generated audio and instrument state remain private and uncommitted.
