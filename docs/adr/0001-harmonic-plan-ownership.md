# ADR 0001: One immutable harmonic plan before realization

Date: 2026-09-10. Status: Accepted and implemented.

## Context

PP-85fb450839cf93b4d707931e exposed a structural defect: a six-chord template
was sampled across an entire 36-bar episode, creating 4/7/7/7/7/4-bar holds.
A later coordinator interpreted displaced chord boundaries as ongoing harmonic
development and retained one melodic variant throughout. Development and mode
conversion independently overwrote other progressions. Regular section lengths
and safe notes did not guarantee regular harmonic phrases or direction.

## Decision

The `harmony` module owns all chord selection. Its `plan_harmony` interface takes
the allocated form, resolved mode, seed, character, coherence and blueprint. It
resolves theme support, harmonic phrases, recall requirements, invariant ground,
apex preparation and final cadence together, then returns frozen `HarmonicPlan`,
`HarmonicPhrase` and `Harmony` values. Input form dictionaries are not mutated.

A small directed phrase-role graph lives inside this module: departure →
continuation → arrival → renewed departure when room remains, with preparation
as the section exit. Each role may receive a statement and restatement before
moving on. Four-bar phrases keep harmonic rhythm local; additional requested
length adds phrases instead of stretching chord slots. Compact transitions and
odd ending tails have explicit handling. Two mode-native phrase families provide
related material; refrain B and C select opposite families. This is a bounded
initial compositional vocabulary, not an exhaustive model of good harmony.

The planner checks exact coverage, agreement between phrase chords and flattened
chords, mobile-phrase motion, role order/restatement bounds, cadence agreement,
ground invariance and final resolution before notes are emitted. Each generated
bar records planner version, harmonic phrase start/length, role and recipe ID.
Melodic style phrases (often two bars) remain distinct from harmonic phrases.

Composition handles melody and voicing; `_develop_sentences` only schedules
register, accompaniment and pacing. The coordinator consumes final chord tuples
and preserves familiar melodic material during harmonic changes. Neither step
may overwrite the frozen chord sequence. The intentional ground continues its
existing cross-cycle melodic development, while its harmony remains invariant.

## Alternatives

- Limiting repeated chord counts would hide the stretching defect and prohibit
  useful pedal points without giving phrases a destination.
- A weighted chord-to-chord graph encodes possible successors but not phrase
  duration, recurrence, arrival or form. A random walk can still loop aimlessly.
- A graph database or general constraint solver adds no useful capability for
  the current small explicit grammar. Add solver machinery only when real
  compositional requirements need it; keep the harmonic-plan interface.
- A new planner followed by the old recall/development/modal overwrites would
  leave the original ownership problem intact.

## Consequences and extension rules

New progressions and mode rules belong in this module. Add mode-native phrase
material with explicit roles, then test the complete planner and emitted score.
Do not add post-planner chord substitutions. If a new feature needs harmony to
change, express its requirement before planning and resolve it here.

Archived scores remain replay artifacts; they are not regenerated. Versioned
metadata explains which planner produced new scores. This does not promise
perpetual identical output for a seed across engine versions.

Contract tests establish valid structure, not musical taste. Protect deliberate
repetition and use real owned-instrument comparisons when changing grammar.
The current four-bar/two-phrase grouping is a policy for mobile passages, not a
universal musical law. A future sustained-pedal mobile phrase needs an explicit
role and its own development/validation contract, rather than bypassing checks.

## Musical reference

Open Music Theory distinguishes presentation, continuation and cadential
functions, including harmonic acceleration toward an arrival. That supports
planning at phrase level; our exact graph and modal phrases are project-specific
compositional choices, not rules asserted by the source:
https://github.com/openmusictheory/openmusictheory.github.io/blob/master/sentence.md
https://github.com/openmusictheory/openmusictheory.github.io/blob/master/schemata-improv.md

## Amendment: finite refrain episodes, planner version 2

PP358 feedback showed that bounded chord holds and a cyclic phrase-role graph
still allow excessive episode repetition. `episodes.py` now supplies an immutable
finite episode arc, shared by the refrain form allocator and harmonic planner.
The current policy supports up to 24 bars per episode. This is a testable choice
for this music, not a textbook maximum. Longer requested forms insert additional
A/episode alternations while preserving exact bar count and the short coda.
They no longer give all residual bars to two episodes. Compact forms retain their
existing two-/four-bar A statements and explicit shortened transitions.

Each arc presents familiar material, develops it, and prepares one return; it
does not restart departure to fill time. Two-bar harmonic spans in presentation
become one-bar spans in continuation, giving the role an audible difference.
The immutable plan validates the complete role sequence against the finite arc.
The arch's larger developmental climb and the ground's deliberate repeated bass
retain their existing policies; the episode bound is specific to refrain form.

Multiple development episodes require independent register/accompaniment/pacing
schedules. Composition resets that state for each contiguous development passage.
The UI supports arbitrary episode letters and any number of A returns. Emitted
score audits check every return, rather than assuming exactly three.

## Amendment: arch role contracts, planner version 3

PP-be89bdae8a19ad09beab8df1 exposed two gaps left by version 2: an unconstrained
arch allocator expanded Answer and Retreat to 12 bars each, and melodic tonic
arrivals forced both ends of every two-bar Answer phrase onto tonic harmony.
The final validator only enforced movement in mobile roles. Thus every Answer
bar became tonic, directly followed by the intentionally static Retreat.

`form.py` now owns arch allocation and explicit role capacities. Answer supports
up to eight bars, Retreat four, opening out sixteen and development thirty-five.
Other roles also have explicit limits. These are product composition policies,
not universal music-theory rules. Requested growth can only use remaining role
capacity. The current single-arch vocabulary supports 16–99 bars (including odd
closing tails); larger explicit arch requests fail clearly rather than pad a
role. All automatic app durations remain supported. Refrain and ground retain
their extensible duration policies.

Answer constraints distinguish a tonic melodic pitch from a tonic chord root.
Compatible diatonic support may remain beneath internal melodic arrivals; only
the whole Answer's first and last bars require tonic harmony. Retreat makes a
brief mode-native move home while retaining its quiet texture. Stable roles are
validated after all recall and theme constraints, including chord-hold limits
and Answer movement. Invalid plans cannot reach note realization.

The arch's development now follows a finite path through optional continuation
and contrasting extension to arrival and preparation. Repeated adjacent phrases
provide a stable basis for melodic variation; departure never restarts after
arrival. The finite arc and section capacity come from the same form module,
and harmony validates the exact path. This supersedes the original cyclic arch
policy described above. A long requested arch still has a substantial development;
structural validity does not establish that the listener prefers its duration.

Long-form verification also exposed that foreground velocity ignored structural
energy, depending only on tension. Arch motif intensity now combines 70% tension
with 30% energy, retaining the local climb while reflecting section-level energy.
Ground and refrain performance policies are unchanged.

## Amendment: supported arch arrival

All arch characters now resolve preparation onto tonic at the apex. The planner
owns this chord change; realization supplies a sustained tonic foreground with
bounded support. Retreat retains its existing moving harmonic plan while adding
a quiet melodic echo. Neither change alters role capacity or theme recall
ownership. See docs/ARCH_RETREAT_AND_CLIMAX.md for archived evidence and gates.

## Amendment: continuous development, planner version 4

The September 12 listening report supersedes the supported one-bar tonic apex.
New arches omit that role. The allocator assigns its bar to development (now up
to36 bars), maintaining full four-bar sentences in regular forms and exact total
length. The last harmonic phrase remains moving/open into release. A separate
phrase intensity annotation cannot rewrite chords or insert a closing cadence.
Its melodic/performance bridge retains motion and leaves finality to the ending.
See docs/PHRASE_CREST.md for the implementation and listening gates.

## Amendment: connected harmonic behaviors, planner version 5

Listening across recent scores exposed a fixed opening and repeated stable-role
material despite different melodies and keys. The user requires variety across
whole pieces, continuity with the opening, and mode-native harmonic language.

The harmonic planner now selects one behavior per score from a bounded vocabulary
in `harmonic_behavior.py`. Question, rocking, descending and hovering have
separately authored material for minor, major, Dorian and Mixolydian. Stable and
mobile roles draw from that same family. Ground remains an explicit invariant.

The interface receives the actual shaped theme, an optional requested behavior,
and bounded recent behavior IDs. Only the source head is currently an explicit
theme-support requirement; later realization still handles other theme tones.
The result adds a stable behavior ID, chord-member bass degrees, and phrase
relations. Composition derives inversions from this result rather than selecting
them in form allocation, and coordinates variation over resolved harmonic spans.
Realization chooses nearby bass octaves without changing harmonic intent.

Refrain A recovers the full opening chord span and the sounded source theme.
Unlike the arch's changed return, a refrain A need not end on tonic: its identity
may include a non-tonic ending, and the coda still provides final resolution.
The final cadence policies remain explicit per mode. Sustained and rocking
mobile phrases have bounded behavior-specific movement checks; the generic
three-chords-per-unit and four-roots-per-piece rules are not universal contracts.
Structural validation and independent emitted-score checks remain required.

Sessions carry recent behavior IDs across changes of key and desktop Next.
Selection prefers unseen or least-recent behavior; prefetch does not count as
heard. Existing archives with no metadata remain replayable. Arrangement retains
its ownership under ADR 0002; no additional chord-selection owner is introduced.
