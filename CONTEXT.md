# Domain

A harmonic behavior is a mode-native family of related phrase material chosen
once for a score. It connects the opening, answer, development and return through
chord movement, harmonic rhythm and planned bass degrees. The harmonic planner
owns its realization and theme-head support; a session carries bounded recent
behavior history without selecting individual chords.

A phrase arrangement assigns vocabulary and complementary activity to both
hands after harmonic planning and before realization. A gesture is a bounded
arpeggio, voiced melody, hybrid or resolving approach around thematic anchors.
The immutable arrangement plan owns selection; realizers own concrete voicing
and attacks. See docs/adr/0002-phrase-arrangement-ownership.md.
A score is a seeded original composition with motif development and harmonic form. A performance maps score beats to expressive seconds, velocities, note releases and sustain events. A renderer hosts a user-owned instrument plugin and produces real audio. Plugin state stores the user's instrument configuration locally. A session connects pieces musically and preserves audio tails.

A harmonic plan resolves the form's chord phrases and recall requirements before
note realization. A harmonic phrase has a span, role, mode-native chord sequence
and arrival. Harmonic phrases are distinct from shorter melodic style phrases.
The harmonic planner is the sole owner of chord selection; melody, voicing and
performance consume its immutable result. See docs/adr/0001-harmonic-plan-ownership.md.

Arch role capacity is owned by `form.py`: additional requested time can only grow
roles with supported capacity. A single arch currently supports 16–99 bars;
longer forms use refrain or ground. Harmony validates the allocated role spans
and their finite trajectories after resolving theme support. A melodic tonic
arrival constrains chord membership, not necessarily the chord root. Stable
Answer/Retreat passages require validation just as mobile episodes do.
