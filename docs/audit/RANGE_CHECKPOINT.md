# Musical range checkpoint — September 7, 2026

Fifty full-length real Kontakt 8 / NOIRE Felt renders: ten seeds (310–319) in each of five profiles. All existing audio/performance checks passed; all 50 score signatures and audio hashes are distinct. No substitute piano was used. The saved local instrument manifest is recorded per render.

| Profile | Render duration range | Maximum peak | Sample whole-file attacks/s | Sample busiest 30s attacks/s |
|---|---:|---:|---:|---:|
| spacious | 207.4–254.4s | 0.376 | 0.62 | 1.00 |
| lyrical | 152.5–175.7s | 0.393 | 1.79 | 2.50 |
| flowing | 117.0–142.5s | 0.554 | 2.62 | 3.33 |
| driving | 94.4–109.7s | 0.578 | 3.24 | 4.30 |
| unfolding | 162.9–185.3s | 0.497 | 1.57 | 3.40 |

The same onset extractor measured the previous generator’s busiest windows at approximately 1.9–2.3 attacks/s. The new driving example reaches 4.30 over 30 seconds, while spacious reaches 1.0. Unfolding rises from roughly 1.1 attacks/s in its opening 30 seconds to 3.40 in its busiest 30 seconds, then settles. These are audible-event measurements of rendered audio, not merely MIDI note counts. Reference previews span about 1.9–7.1 attacks/s, but ensemble instrumentation and excerpt position prevent using this as a similarity score.

## What the scores suggest — not a listening claim

- Spacious gives the theme more room and leaves extended gaps. It intentionally goes sparser than the measured reference excerpts; the retreat may feel too empty and needs a human audition.
- Lyrical keeps a longer singing line over relatively light support. Phrase identity is clearer because each piece develops one generated theme.
- Flowing maintains regular accompaniment while the melody leaves space. It is a middle ground between the earlier restrained output and the driving profile.
- Driving has substantially more sustained motion, with audible support and a compact arc. At the default 48 bars it is shorter than most reference tracks; use more bars for a longer development. Its energetic opening may still leave less contrast than an ideal concert piece.
- Unfolding provides the clearest within-piece pace contrast: a sparse opening, increased subdivision and tempo through development, then a return toward the opening pace.

## Checked and pending

- 26 automated tests pass, including idea identity, harmonic spelling, performance bounds, distinct slow/fast behavior, and playback threading/error handling.
- All 50 renders pass duration, silence/coverage, clipping, structural velocity shaping, bounded timing, pedal and pitch/harmonic movement checks.
- Three real-audio style-boundary joins pass finite/clipping checks; maximum sample boundary change is about 0.00121. Their musical effect still needs listening.
- Fifteen opening/build/return WAV excerpts were checked for length, finite samples, non-silence and clipping; fixed gain retained, no per-excerpt normalization. Files: renders/listening/. Full pieces: renders/styles/<profile>/piece-310.wav.
- Agent audio perception is unavailable in this session. Emotional effectiveness, memorability and resemblance to the reference vibes remain pending listener feedback. This checkpoint establishes expanded range and technical stability, not artistic completion.
- Reference audit remains limited to preview audio features, artist/edition evidence and the publicly available Butterflies score; it is not a full-song listening analysis of all fourteen recordings.
- No UI work started. The broader goal remains active.

## Pianistic key-release revision

Repeated the full 50-render check after correcting held left-hand spans. Simultaneous bass/support fits within a generous tenth; earlier keys release before wider left-hand travel while CC64 carries resonance. Removed redundant bass-answer notes that crowded the new accompaniment patterns. A 50-score regression verifies no overlapping left-hand keys more than 16 semitones apart. This is a useful physical constraint, not a complete model of hand biomechanics. Listening samples and measured audio artifacts were refreshed.
