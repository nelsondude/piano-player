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

Contextual repetition policy chooses a changing layer and relative-tail variant;
required formal recall remains owned by harmony. Arrangement owns second-voice
entry and complementary hand activity; the counter-melody realizer consumes
resolved harmony and emitted thematic anchors. Multi-bar ostinato phase follows
a formal section across melodic phrase boundaries and restarts on a formal
return. Compound duple (6/8) and simple triple (3/4) share a three-quarter score
width but have different felt pulses. See docs/MUSICAL_EXTENSIONS.md.

Whole-piece repetition memory belongs to `repetition_texture.py`, an arrangement
realization stage after both hands are audible in the score and before expression.
It assesses every section using combined two-hand ideas, then varies weak support
attacks or existing voice balance while retaining bass, thematic heads and cadences.
Its immutable decision records explain retained and varied cells. This complements
the melodic development grammar rather than selecting harmony a second time.
See docs/adr/0004-whole-piece-repetition.md.

Melodic ending memory (`phrase_endings.py`) is independent of combined-texture
memory: accompaniment/harmony differences cannot excuse repeated melodic tails.
It realizes bounded alternative approaches/open destinations after meter mapping,
before optional voices, preserving heads, cadential goals and explicit literal
recalls. See docs/adr/0005-melodic-ending-memory.md.

A foreground idea can be a melodic line, an arpeggio theme, a voiced-chord
pattern, or an upper pedal tone over changing harmony. `foreground.py` selects
and describes the source idea before harmonic planning and supplies actual
phrase events, rather than optional gap-filling notes. The arrangement planner
reserves the right hand for that idea; existing embellishment applies to the
melodic-line family. See docs/adr/0006-foreground-ideas.md.
