# Harmonic context fix — 10 September 2026

The user judged the new Flowing development excerpt less repetitive, but heard
wrong/off notes around 0:32 and 0:37. Preserve that positive assessment and the
exact source: renders/repetition/after/flowing-developmental_arch.json, seed 41,
48 bars, A minor, 4/4. The excerpt begins at full-track time 62.946407 seconds.
The reported score and excerpt are also preserved in renders/repetition/harmony-fix.

## Reproduction and cause

- At excerpt 30.827s, G4 natural appears over an E7 accompaniment containing G-sharp.
  At 31.135s a sustained A4 is an unresolved fourth over that dominant, lasting
  through the user's 0:32 marker. Another G natural appears at 33.183s.
- The preceding G4 key remains down across the dominant's pedal clear, so clearing
  the pedal alone does not remove this carryover.
- At 37.110s the crest ornament plays F5, then resolves to E5 at 37.286s. The F key
  releases, but the pedal never lifts between those events. The intended brief
  dissonance remains sounding underneath its resolution.

These are harmonic-context and sustain problems, not an accidental global key
change. The old palette audit permitted both natural and raised sevenths and did
not inspect their simultaneous harmonic context. The new opening construction
also allowed a longer melody note to cross the chord-change pedal clear.
Four tests in tests/test_harmonic_context.py failed before the fix and pass after.

## Change

Use the raised seventh consistently over the minor dominant, including restored
melodic heads. Choose a nearby chord tone for a long, non-recalled terminal note
over that dominant. Release a preceding natural seventh before the dominant
pedal clear. Add a short pedal clear at the crest ornament's resolution, so the
neighbor actually stops sustaining. Brief passing tones remain available.

The corrected Flowing score has exactly the same motif onset positions and times,
the same phrase allocation, and the same form as the reported score. Corrections
change selected pitches, two key releases, and the crest pedal events. The four
continuation variants and three opening constructions remain in use.

Musical reference: [Open Music Theory: Strengthening Endings with V7](https://viva.pressbooks.pub/openmusictheorycopy/chapter/strengthening-endings-with-v7/)
explains the raised seventh in a minor-key dominant. This is contextual practice,
not a claim that all non-chord tones or simultaneous semitones are errors.

## Verification and listening

154 Python tests pass. The identity audit passes 324 pieces / 441 development
transitions. The 864-case matrix has no new regressions; the same three existing
Reverie colour cases remain (docs/audit/harmony-fix-matrix.json).

The corrected full Noire performance and matched excerpt pass render validation.
Listening preference is still the user's judgment; no subjective audition by the
agent is claimed.

- [Reported excerpt](/Users/alex/Documents/ChatGPT/piano-player/renders/repetition/harmony-fix/reported-development.wav)
- [Corrected excerpt](/Users/alex/Documents/ChatGPT/piano-player/renders/repetition/harmony-fix/corrected-development.wav)

The new excerpt retains the original timing, so 0:32 and 0:37 can be compared
directly. Full corrected score, WAV and render report are alongside it.

Additional full Noire checks passed for Driving arch in 12/8 and Spacious refrain
in 3/4. Instrument state remained unchanged in all three renders. Production
build/install completed; all installed Python modules match the workspace.
