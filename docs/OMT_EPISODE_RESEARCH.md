# Open Music Theory research: PP358 episode repetition

2026-09-10. Research and proposed experiments; no engine change in this task.

## Listening evidence and code diagnosis

User explicitly reports that episode B of PP-358ec1441f5317ef5be12cfd lasts a
while and feels very repetitive. Its 40 bars last about 71 seconds, between
four-bar A refrains lasting about eight seconds. This is planner version 1.
The complaint concerns the experienced episode, not only identical chords.

blueprints.section_plan fixes each A at four bars and divides residual length
between B and C. harmony.plan_harmony then repeats each role twice and follows
a cycle back to departure. In this B, the original eight-bar departure returns
at episode bars 25–32. Each full harmonic phrase uses one chord per bar. Calling
a different chord tuple continuation does not ensure an audible continuation.
The current tests successfully protect safety, coverage and familiarity, but
cannot certify that an episode earns its duration.

## Source-grounded principles

- [Phrase archetypes](https://viva.pressbooks.pub/openmusictheory/chapter/phrase-archetypes-unique-forms/): phrases have goals; continuations may use smaller units, increased rhythmic activity, sequences or quicker harmonic changes. Periods distinguish weaker and stronger endings. These are flexible models, not compulsory templates.
- [Expansion and contraction](https://viva.pressbooks.pub/openmusictheory/chapter/expansion-and-contraction/): expansion is understood against an expected phrase trajectory. The chapter identifies distinct ways to extend it, rather than treating length as undifferentiated space.
- [Rondo](https://viva.pressbooks.pub/openmusictheory/chapter/rondo/): refrains may themselves comprise multiple phrases. Episodes vary in stability and can lead into a retransition that prepares A. This supports planning internal functions, not a universal episode/refrain duration ratio.

These chapters largely address classical tonal practice. Applying their formal
principles to the project's Dorian/minimal piano idiom is an engineering and
compositional hypothesis; their cadence prescriptions should not be copied
mechanically into modal music.

## Recommended next experiments, in order

1. **Form experiment:** keep the musical vocabulary and shorten PP358's episode
   arc, returning to A earlier. Compare with the archived original. Do not
   reallocate the removed bars into an inflated coda. If exact total duration is
   required, make the form choose meaningful additional material explicitly;
   otherwise allow the piece to end naturally. Test 16/24-bar episode candidates
   as project hypotheses, not textbook limits.
2. **Development experiment:** retain an episode's length but give continuation
   observable behavior: a related two-bar unit followed by shorter units, or
   longer initial harmonic holds followed by faster changes near the arrival.
   Preserve the recognizable melodic head and the preferred regular larger
   grouping. Change one developmental mechanism per comparison, rather than
   layering simultaneous novelty into both hands.
3. **Combined form:** select complete sentence/period-inspired episode arcs with
   a planned endpoint and optional, explicitly justified extension. Ending a
   completed arc should normally exit to A; restarting its departure requires
   an explicit larger-form reason. Separate the return preparation from the
   episode's thematic body. Strengthen A with an answer when appropriate rather
   than assuming that every refrain must remain four tonic bars.

## Architectural implications

Keep the immutable single-owner harmonic plan. Add a form-level episode plan
with phrase relationships, endpoint, extension choice and expected duration.
Represent harmonic events with durations so harmonic rhythm can change within
an arc. Supply developmental intent to melody realization as well as harmony.
A bounded path through an episode should end, rather than traverse a cyclic
role graph until a bar budget runs out. This is an evolution of the current
seam, not a return to downstream chord rewrites.

Check realized events for the mechanism requested (e.g. actual shorter motif
units or faster chord changes), endpoint coverage and retained identity. Keep
all note-safety and owned-Noire checks. Compare full episodes including the
return, not only small windows. User listening is the acceptance signal for
repetition; no minimum count of unique progressions can substitute for it.

## Implemented follow-up

User authorized proceeding without further questions. Planner version 2 adds
finite refrain episode arcs shared by form and harmony, a 24-bar episode policy,
additional A/episode alternations for longer exact-length requests, and slower
presentation harmony followed by faster continuation harmony. Other form
policies remain intact. See the amendment to ADR 0001 and the finite-episode
entry in DECISIONS.md for completed verification and installation.

PP358 comparisons include complete B and its next A at original dynamics:
[Archive](../renders/episode-arcs/358-before-opening_out.wav),
[form only](../renders/episode-arcs/358-form-only-opening_out.wav),
[combined revision](../renders/episode-arcs/358-after-opening_out.wav).
The form-only control uses a private snapshot of the actual prior planner.
The selected combined revision has a clear observable increase in harmonic
change rate toward its ending and returns to A sooner. These are compositional
mechanisms supported by the research, not a claim that a listener preferred it.
