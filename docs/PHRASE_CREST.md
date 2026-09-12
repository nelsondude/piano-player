# Continuous phrase crests

September 12, 2026. Implements the user's approved climax research recommendation.

The previous repair made every arch apex a one-bar tonic arrival with a single
held tonic melody. The user heard this as the piece ending and then continuing.
The replacement removes the separate apex role from newly composed arches.

## Form and harmonic direction

Form allocation keeps the requested total length, including 16–99-bar and odd
requests. The former apex bar belongs to development; regular development now
consists of complete four-bar phrases, with capacity 36 instead of 35 bars.
Short odd requests retain explicit shortened phrases. Other role capacities and
refrain/ground allocation are unchanged.

Harmonic planner version 4 gives the final development phrase moving, mode-native
harmony ending on preparation, rather than forcing an interior tonic conclusion.
Compact three-bar transitions also move through an intermediate chord instead
of holding the same preparation twice. The actual ending retains its deliberate
cadence. No harmonic choice is deferred to the performance renderer.

## Peak and continuation

`crest.py` annotates the last up-to-four development bars and first up-to-four
release bars as one intensity span. Energy rises and eases continuously across
this span. The peak is inside development, before the handoff. Spacious, Reverie,
and the shortest compact developments use a gentler wave; they have no contract
requiring a globally loudest summit. Other characters get a stronger phrase crest.

The existing melody continues; there is no apex melody replacement, mandatory
held tonic, high-register override or Reverie-specific approach/arrival solo.
The first release phrase retains the preceding melodic register and related
continuation. Coherence controls how closely that continuation follows the prior
variant. The explicit changed-return section still supplies literal recognition.
An exact mid-form restatement is not compulsory in compact pieces.

The immutable phrase arrangement carries the accompaniment pattern and gesture
across the handoff. The final development bar no longer invokes its old protected
breath in pattern selection. Performance treats the bridge as continuing music,
with a modest phrase release instead of the large section-ending slowdown.
Dynamics and touch express the shared intensity shape; no random timing noise
is introduced. A climax no longer needs to be louder or higher than every other
moment in a gentle piece.

The UI's arch description now describes developing expressive phrases. Historical
apex labels remain readable for archived scores. Archived replay is not rewritten.

## Verification

Before editing, preserved three latest exact archived arches and six workspace
baseline scores under `renders/phrase-crest/`, along with a private engine snapshot.
The archives are listening history, not inferred negative ratings. Current-turn
feedback supplies the reported false-ending symptom.

New tests failed before the implementation. They cover all allocator lengths and
arrangements, all six characters, three meters and four modes at the composed
score seam: no separate apex, moving melody on both sides, register continuity,
retained accompaniment, open harmony and a bounded phrase slowdown. Legacy tests
that required a one-note apex or abrupt tempo maximum now check continuous
phrases and the real ending. Quiet waves are not forced to exceed the return's
velocity. Existing safety, theme identity and coherent variation gates remain.

A 216-case matrix (characters × modes × meters × lengths/controls) passed emitted
score safety, form, support-clash and familiarity checks. Full combined tests,
real Noire renders and final installation are recorded in docs/DECISIONS.md and
`docs/audit/phrase-crest-*.json`. The render script saves the six bars before and
six bars from the release handoff, and full pieces, so a false ending cannot be
hidden by a clip that stops at the peak. Objective gates do not establish the
listener's preference; the key listening criterion is whether continuation feels
natural after the high point.

Concurrent phrase-vocabulary work is preserved and included in final validation.
The two tasks coordinated to have this task perform one combined installation.
