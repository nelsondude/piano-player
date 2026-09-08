# Independent theme review

`scripts/audit_theme_identity.py` is a black-box score audit for the four theme
objectives. It deliberately ignores `theme_operation`, `recall`,
`development_change`, and related declarations. Section and phrase labels are
used only to locate musical spans; the assertions compare emitted motif pitches,
score-time attacks, performed note durations, accompaniment attacks, sounding
bass pitch classes, and elapsed bar times.

The default matrix is five styles, six lengths (16, 24, 32, 48, 80, and 96
bars), three coherence settings (0, .7, and 1), texture settings 0, .5, and 1,
and seeds 0 through 19: 5,400 pieces. Run it with:

```sh
uv run python scripts/audit_theme_identity.py
```

Tests can import `audit_piece(piece)` to apply the same checks to deliberately
corrupted score dictionaries; it returns per-objective failure messages and the
number of development-sentence transitions that were applicable.

The audit requires a three-note hook with unequal inter-onset intervals, its
rhythmic and melodic repetition inside the question, the same sounding hook at
the start of the answer, and a long tonic answer arrival on beat one or three
with space after it. The first changed-return phrase must reproduce the opening
notes over the return's available span and must sit between the apex and final
resolution. Its motif must also have lower median velocity, lower median
register, and a lower pitch ceiling than the apex motif. These are objective
release proxies rather than claims about a listener's emotional response.

For development, only complete four-bar sentences are compared. Melody rhythm
and intervals must remain fixed. Each adjacent pair must change exactly one of
register (a uniform octave displacement), accompaniment attack pattern, bass
pitch-class sequence, or pacing. Pacing is inferred from elapsed bar times and
uses a four-percent threshold so phrase rubato does not masquerade as a tempo
change at the default texture. Texture 0 deliberately removes accompaniment,
while texture 1 can saturate its attack mask. At those extremes the audit
requires at most one changed emitted axis and separately counts transitions
where the accompaniment-only change is inaudible. Short pieces with fewer than
two complete development sentences cannot
exercise this between-sentence claim; the script reports the total number of
applicable transitions so that omission remains visible.

This is score evidence, not a listening test. A bass pitch class is only a proxy
for perceived harmonic function, duration is measured in performed seconds,
and attack-pattern equality does not measure accompaniment loudness or voicing.
The audit also cannot establish that a human listener finds the hook memorable
or the answer emotionally conclusive. Those claims still require rendered Noire
listening examples. Existing meter, performance-clock, range, pedal, and render
checks remain separate and must continue to pass.

## Initial result

An earlier full 1,800-piece default-texture run found 132 driving-style
violations caused by same-pitch cleanup changing an accompaniment attack at an
octave-shift boundary. Reserving the melody octaves in the accompaniment
voicing removed that interaction. The final evidence is recorded below after
the expanded texture matrix and real-render review.

The final expanded run passed all four objectives across 5,400 pieces and
7,983 applicable development-sentence transitions. This includes coherence 0,
.7, and 1. The coherence-0 cases all contained a literal changed return after
the apex. At texture 0 and 1, 2,688 accompaniment-only transitions were masked;
none changed a second emitted axis. At the default texture every applicable
transition changed exactly one axis. Across the whole matrix the changed return
also remained below the apex in median motif velocity, median motif register,
and maximum motif pitch.

The original-NOIRE verification contains 50 renders: ten seeds for each of the
five styles. All 50 score hashes and all 50 audio hashes are distinct, every
independent theme check and render check passes, and every record uses the same
captured Kontakt 8 / NOIRE Felt state hash. Independent inspection of five
emitted score JSON files, one per style, reproduced the pass and the literal
post-apex return. In those samples the return's median motif velocity was 21.5
to 23 points below the apex and its median register was 12 to 23 semitones
lower.

The renderer log includes Kontakt `PresetSlotManager::selectSlot` warnings even
though all renders completed with the expected instrument-state hash, full
audible-note coverage, no clipping, and passing structural checks. This review
therefore treats the warning as non-fatal evidence from the host, not proof that
the plug-in produced no internal diagnostic. The 16- and 24-bar CLI forms still
cannot always demonstrate a between-sentence change; automatic lengths of 32
bars and above contain at least two complete four-bar development sentences.
