# Retreat and climax: September 10, 2026

The four newest archived developmental arches (PP-eb3e61eb89142d4a39b448fd,
PP-148e6021084c1ddf1f9f230f, PP-b33f38fdd3ced690f4e42c15 and
PP-e9781b0e9aa53574b26f2099) are Driving/Mixolydian with Texture 1,
Touch approximately .923 and Expression 1. Each has a four-bar retreat containing
exactly four bass notes and no foreground. Each one-bar climax has 12 compound
accompaniment attacks, four motif notes and an additional appoggiatura, on VII.

The positively rated PP-1178b098f680f8f25efa702e has the same section mechanisms.
The four latest pieces are unmarked, not negative ratings; the user's current
report is the evidence of dissatisfaction with these passages. Shared mechanisms
identify likely causes, not proof that every such piece is disliked.

## Causes and changes

Retreat explicitly discarded all melodic events, set density to zero, and
suppressed all patterned support. The earlier four-bar cap fixed duration but
left bass-only texture. It now retains a quiet echo: a familiar head tone and a
settling answer per phrase, over the existing moving bass. Phrase lengths,
harmonic movement and the capacity limit remain intact. Texture zero still
retains the foreground, as elsewhere in the generator.

The climax's support mask was bypassed by high Texture; compound-meter filling
then restored additional attacks. The climax now keeps its support mask through
both controls, including Reverie. In the five archived settings, accompaniment
falls from 12 attacks to three.

Non-Reverie climaxes prolonged the preparation chord and overlaid a separate
neighbor gesture on the thematic fragment. They now resolve to tonic, through
the harmonic planner, with one sustained foreground arrival. Its register stays
near the preceding melodic note rather than jumping to an independent high
anchor. The added appoggiatura is removed. Reverie's existing tonic arrival is
retained with the improved support mask. Mode-native preparations remain intact.

The previous theme audit required every return note to remain below the climax.
That is too prescriptive: culmination can come from harmonic resolution,
duration and touch. The audit retains literal theme recall and quieter return
requirements; composed-score tests check step-sized crest continuity instead.
The suspension test now exercises Driving's remaining valid prepared suspension
seams; Flowing's former dominant-climax/tonic-release seam no longer exists.

## Structural choice

Keep the developmental arch's brief retreat and single high point, but improve
what they do. These are useful contrasting roles; the implementation made them
empty and overburdened. Do not require them in every piece: Refrain already offers
recurring themes and contrasting episodes without either dedicated section,
and Auto already chooses between Arch and Refrain. No extra random section
omission or redistribution is introduced into the bounded arch allocator.

This is a conservative first revision, not a claim that every climax should
always be a sustained tonic or that all listeners will prefer it. Further listening
can establish whether varied crest gestures or optional arch roles are warranted.

## Verification and listening

Two new composed-score regression tests exercise six characters, three meters
and three Texture settings. They cover audible retreat foreground, bounded
accompaniment, tonic arrival, removal of the added ornament, and melodic
continuity. Both failed before the fix and pass afterward.

The 864-case score matrix has no new regressions; the three existing sparse
Reverie/Major/Ground colour failures remain (`docs/audit/arch-roles-matrix.json`).
Sixteen full owned-Kontakt-Noire renders pass real audio validation: the five
exact archives and their revisions, plus six fresh character cases. All 11
revised scores pass support-clash and thematic familiarity audits. Saved plugin
state is unchanged. Audio validation measures rendering integrity; it is not a
subjective listening verdict.

Exact archives are preserved privately under `renders/arch-roles/`. Workspace
regeneration before this change was not byte-identical to archived performances;
the representative pre-change workspace control is saved separately and never
presented as the original. All five revised archive comparisons reproduce exactly
with the final source. Each before/after retreat and apex WAV includes two bars
on each side, so the transitions remain audible. Full audio and machine-readable
checks: `docs/audit/arch-roles-audio.json`.

Final verification: all 194 tests pass. The app is built and installed; all 27
installed engine modules match the workspace and all 11 revised rendered scores
reproduce exactly with the installed interpreter. Restart an already-open app
to generate with this revision. Archived playback remains exact. No commit made.
