# Breathing, rubato and dynamics: investigation

2026-09-08. Scope: establish what current generations actually do and specify a usable performance design. This is an investigation checkpoint, not an implementation or listening approval of new behavior.

The user's impression has measurable support. Most characters have small tempo variation and little phrase-shaped timing; 3/4 conversion drops the source interval carrying their cadence slowdown. Reverie already couples timing and touch, but its repeated two-bar shape is almost invariant. More global randomness or simply raising Touch would not address these limitations.

## Evidence from current generations

Reproduce with `uv run python -m scripts.audit_expression`. Full numeric output: `docs/audit/expression.json`. The matrix covers 324 scores: six characters, three blueprints, three meters, seeds41/2102/2401,48bars, default controls. These are sampled cases, not a claim about every possible score.

Median phrase-ending slowdown, measured as100×(1−last interval BPM / maximum BPM in that phrase); coda excluded. Table entries aggregate each score's median. The measure includes section movement within the phrase; it is a performed score-clock measurement, not onset-density inference.

| Character | 4/4 | 3/4 | 12/8 |
| --- | ---: | ---: | ---: |
| Flowing | 3.19% | 0.00% | 3.19% |
| Driving | 1.60% | 0.00% | 1.60% |
| Lyrical | 5.48% | 0.00% | 5.48% |
| Spacious | 9.28% | 0.00% | 9.28% |
| Unfolding | 7.62% | 0.00% | 7.62% |
| Reverie | 20.09% | 7.60% | 20.09% |

Whole-piece bar-tempo90th/10th percentile ratios in4/4 are about1.017 Driving,1.036 Flowing,1.037 Lyrical/Spacious,1.058 Reverie,1.802 Unfolding. Thus large piece-wide movement already exists in Unfolding; ordinary characters remain much steadier. Bar tempos use duration-derived harmonic means so internal rubato does not masquerade as section acceleration. BPM is quarter-note based;12/8 comparisons use ratios to avoid confusing quarter and dotted-quarter pulses.

Six fresh full saved-state Kontakt Noire renders cover Flowing4/4, Driving4/4, Spacious3/4, Unfolding3/4, Reverie4/4 and3/4, all seed2401. Audit rechecks current score equality, WAV hashes, prior render validation, finite score-clock agreement, non-silence and headroom. Climax versus opening RMS increases3.25–7.38dB. These are real audio differences, but include texture, pitch/register and pedal as well as velocity. MIDI velocity is not linearly interchangeable with loudness. Files remain ignored under `renders/expression/`.

Older blueprint WAVs were not reused: their saved notes no longer matched the current worktree, although tempo maps matched. New renders avoid treating stale notes as current evidence. Kontakt's previously documented nonfatal PresetSlotManager diagnostic recurred; all six render validations passed.

## Earlier listening references

`docs/REFERENCES.md` identifies Una Mattina, Divenire, Experience, ICARUS, Breathing and the other supplied selections. `docs/REVERIE.md` identifies the later Austin Farwell references New Home and Evening Sky, plus publisher previews of New Home and By the Seaside. These are the right reference families for lyrical breathing and longer builds, not evidence that all use the same curve.

The local New Home and Evening Sky recordings are still present and their hashes match the prior analysis. Prior active-window RMS spreads are10.69dB and14.01dB respectively. Those are different statistics from climax/opening contrast and must not be compared directly. Existing onset intervals combine notated rhythm, rests, chords and rubato. There are no verified score-aligned beat annotations here, so this investigation does **not** claim that either recording slows by a particular percentage. The old267.9BPM Una Mattina estimate remains rejected. Precise artist-specific calibration requires manually checked beat anchors against the matching score/performance; running a beat tracker alone would not establish it.

The alternative requested by the user—research-informed ranges and direct generation verification—is the basis of the recommendation below. Numeric targets are audition starting points, not measurements of those artists or universal human-performance limits.

## Research and musical interpretation

[KTH Phrase Arch](https://www.speech.kth.se/music/performance/Texts/phrasing.htm) describes hierarchical phrase/subphrase acceleration and deceleration with similarly shaped loudness, including adjustable intensity. This directly supports one musical gesture driving both timing and dynamics.

[Probing the underlying principles of dynamics in piano performances](https://www.frontiersin.org/journals/psychology/articles/10.3389/fpsyg.2023.1269715/full) examines expressive dynamics and discusses phrasing, pitch and tempo relationships. This supports using several musical cues. It does not justify a universal velocity-to-BPM formula.

Our design inference: often lean forward and grow together, then release together. Also allow a broad, loud arrival, a quiet flowing passage, or an accented held note. Melody contour, harmonic arrival and phrase role can override simple positive coupling.

## Recommended experience

Add **Expression: Restrained — Natural — Expansive**, default Natural, applying at the next piece boundary. Keep Pace as average speed and Touch as attack weight. An advanced disclosure can separate Timing freedom and Dynamic range; most listeners should only need Expression. Show the resolved profile for reproducibility.

Character sets the baseline: Driving stays more even; Lyrical and Reverie breathe more. Blueprint assigns the long trajectory and meaningful arrival points. Developmental Arch grows toward its crest and broadens home; Ground keeps an anchoring cycle and saves larger breaths for variation boundaries; Refrain varies the presentation of recognizable returns. Random each song may select a bounded expressive profile from the seed; it should not roll independent tempo changes every beat.

Suggested **Natural** audition ranges:

- Ordinary lyrical phrases: end5–12% below their local crest, with roughly2–5% forward motion through the body.
- Important cadences and final releases:15–25% below local crest; reserve larger broadening for Expansive and deliberate dramatic endings.
- Driving phrases:2–6% local breathing, stronger only at structural arrivals.
- Ordinary whole-piece development: roughly5–15% tempo travel between stable section centers; preserve Unfolding's intentionally larger dramatic trajectory.
- Phrase velocity envelope: initially4–10 MIDI units peak-to-release, preserving melodic accents and softer support. Use stronger8–16-unit gestures selectively. Evaluate through Noire, not MIDI numbers alone.

Example: a local crest at90BPM falling to81BPM is10% slower and lengthens a beat from667ms to741ms. A20% slowdown to72BPM lengthens it to833ms. These are clearly different musical gestures; defaults should not apply the larger one to every two-bar boundary.

## Concrete implementation contract

1. Plan expression in normalized **actual phrase position**, using existing phrase groups, cadence labels and blueprint sections. Compute it after final meter selection. The present3/4 mapping samples old within-bar positions0,1,2 and omits3, where cadence drag lives; changing a scalar cannot fix that reliably.
2. Represent piece/section travel separately from phrase arch, terminal release and note accents. Use a smooth clock, integrated into seconds; derive MIDI, notes, pedals and bar times from the same map. Preserve explicit meter and fixed millisecond onset offsets.
3. Give tempo and velocity a shared latent phrase gesture with independent strengths. Add independent arrival weight so loud climaxes can broaden. Sample velocity at each note's actual phrase position and preserve foreground/support hierarchy.
4. Vary crest location and strength modestly by seeded phrase identity and musical role. Related returns should remain related. Avoid identical20% braking every phrase and abrupt jumps at section boundaries.
5. Persist resolved settings and seed; include them in preparation/cache keys, continuous playback, CLI/API, diagnostics and native preference migration. Existing Pace/Touch settings must retain their meaning.
6. Verify resulting fractional-beat clock and velocities across meters, styles, blueprints and control extremes. Check phase-aligned release strength survives meter changes, stronger Expression increases intended contrast without clipping, and timing remains consistent across MIDI and audio.
7. Audition matched restrained/natural/expansive excerpts through the saved Noire, retaining identical notes and relative output gain. Include a normal phrase, a crest, a return and the complete ending. Listening decides the default; numerical checks cannot prove that it feels human.

Decision: pursue a contextual performance layer with one primary Expression control. The investigation establishes the missing behavior and a bounded design, while verifying existing real generations already span subtle to strong timing and substantial dynamics. New controls and the meter correction are follow-on implementation work; no production composition or native app behavior was changed in this investigation.

## Shipped implementation — 2026-09-08

The follow-up request authorizes implementing and installing the change. **Expression** is now a persisted, always-visible native picker: Restrained (0), Natural (.5, default), Expansive (1). CLI/API accept `expression` continuously from0to1. Existing Pace, Texture, Touch and Coherence preferences remain intact. Controls are disabled during playback; stop, choose, then play. Changes discard incompatible prepared scores and follow continuous playback into subsequent pieces.

`piano_player/expression.py` applies phrase timing after final meter realization and instrument-independent voicing. It replaces the old performed clock while retaining the notated notes. Every phrase includes its start, crest and terminal release in the actual meter; this fixes the lost3/4 ending sample. Tempo and velocity use a shared smoothstep arch, with seeded crest location and amplitude, quieter support and preserved melodic foreground. Onset displacement remains in milliseconds. Notes, durations, pedal and bar boundaries are rebuilt against the same quarter-interval clock used by MIDI export and live scheduling.

Natural ordinary release targets are approximately3.4–4.6% Driving,6.8–9.2% Flowing/Unfolding,7.65–10.35% Lyrical,8.5–11.5% Spacious and9.35–12.65% Reverie. Ground reduces ordinary breathing20% to retain its repeating pulse. Major section endings target16–22% (Driving10–15%); coda20–25%. Restrained scales these gestures to35% and Expansive to165%, with a38% maximum requested release. Realized slowdown can exceed the local target when entering from a faster section; audit measures actual tempo intervals rather than trusting these targets.

Blueprint and energy govern section travel. The explicit8% development-sentence pacing step is retained, with sentence tempo normalized so rubato does not add or erase a structural axis. Unfolding retains its much larger long-range development. Apex can broaden despite high velocity. Existing composed note accents remain; the new shared envelope adds controlled shading, with support at55% of the lead's adjustment. No universal velocity-to-dB conversion is assumed.

Verification: `uv run python -m scripts.verify_expression --audio` covers486 score percentage/identity/safety cases and216 odd-length extreme-control cases, plus30 full real Noire renders. Tests independently check meter-invariant release, monotonic Expression strength, preserved notes/microtiming, default and seed reproducibility, dynamic changes in both directions, same timing/velocity after MIDI export and cache invalidation/continuation. Detailed numeric outputs: `docs/audit/expression-upgrade.json` and `docs/audit/expression-audio.json`. Matched phrase/crest/return/complete-ending excerpts remain ignored under `renders/expression-upgrade/` at their original relative levels.

The earlier investigation's reported324 score count was a documentation arithmetic error: its six characters×three blueprints×three meters×three seeds were162 cases. The new verifier derives and records its actual counts. Artist-specific rubato percentages remain unclaimed; this release is verified against the declared musical ranges and actual generated clocks/audio.

### Final installed checkpoint

117 tests and702 score checks pass; all30 final WAV hashes/current scores/state hashes are rechecked. Maximum rendered peak is0.361946. Swift typecheck, production build/install and whitespace checks pass. The installed engine files match workspace source. The native picker is visibly present; Expansive survives a quit/relaunch; final selection is Natural. Live Kontakt playback resumed with the user's existing Flowing/Refrain/12/8 and other preferences. Live first-audio and health events are saved in `docs/audit/expression-installed.json`; that piece's reconstructed score has8.03% ordinary and19.38% major-ending median slowdown. Its measured maximum processing block is12.90ms against46.44ms available.

Matched seed2401, Developmental Arch,4/4, neutral other controls:

| Character | Ordinary release: Restrained / Natural / Expansive | Major release: Restrained / Natural / Expansive |
| --- | --- | --- |
| Flowing | 2.73% / 7.80% / 12.86% | 7.15% / 20.42% / 33.69% |
| Driving | 1.36% / 3.90% / 6.43% | 4.79% / 13.68% / 22.57% |
| Reverie | 3.82% / 10.90% / 17.99% | 7.15% / 20.42% / 33.69% |

Flowing's median within-phrase lead velocity contrast increases14.06%→17.33%→19.70%; Reverie's18.92%→21.92%→25.37%. Contrast here is100×(maximum−minimum)/maximum MIDI velocity within each phrase, then median across phrases containing melody notes. It includes composed accents, uses identical notated notes across settings, and is not an audio loudness percentage. Table data: `docs/audit/expression-summary.json`. Expression is shipped and technically verified; subjective preference remains a listening judgment.

## Auto expression

Choose **Auto · each piece** when you want variety without choosing the amount yourself. It makes one reproducible choice of Restrained, Natural or Expansive from each piece's seed, character and resolved blueprint. Natural is most common. Driving favors steadier choices; lyrical characters allow more expansive choices; Ground Variations favors a stable pulse. A choice remains fixed for the piece, and consecutive pieces may choose the same setting. The UI displays the current piece's resolved choice during playback.

The manual default and saved manual preferences are unchanged. Auto persists as a policy through prepared-score reuse and continuous playback; only the final performance resolves it. Score JSON retains `customization.expression = "auto"` and records the numeric resolved amount and label in `performance`. The native picker uses a private−1 preference tag but sends the explicit string `auto` to the engine. CLI: `uv run python -m piano_player render --expression auto --seed 42`. Numeric0–1 remains supported. Selecting the equivalent manual amount with the same other inputs produces identical notes, clock, velocities and performance metadata.
