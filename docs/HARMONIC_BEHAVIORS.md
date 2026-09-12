# Connected harmonic behaviors

New generations use harmonic planner version 5. A score selects one of four
behaviors, with separately authored material in minor, major, Dorian and
Mixolydian. Selection happens once; later roles draw from the same family.
Archived performances are replayed as saved.

| Behavior | Musical idea | Later connection |
|---|---|---|
| Question | Familiar tonic-to-preparation motion | Related answer and directed development |
| Rocking | Alternating roots; starts over VI/vi or IV | Returns to the oscillation after related contrast |
| Descending | A stepwise descending opening bass through inversions | Related bass targets and phrase transformations |
| Hovering | Longer chord holds and common-tonic bass where supported | Held pairs give way to movement, then return |

Representative four-bar openings at a fixed 48-bar flowing setting:

| Mode | Question | Rocking | Descending | Hovering |
|---|---|---|---|---|
| Minor | i–i–iv–V7 | VI–i–VI–iv | i–III–VI–i | i–i–iv–iv |
| Major | I–I–IV–V7 | vi–I–vi–IV | I–V7–vi–iii | I–I–IV–IV |
| Dorian | i–i–IV–IV | IV–i–IV–♭VII | i–♭VII–IV–i | i–i–v–v |
| Mixolydian | I–I–IV–♭VII | IV–I–IV–♭VII | I–v–vi–I | I–I–IV–IV |

Each entry is a bar, including repeats. Stored modal chord labels use VII;
the table spells out ♭VII relative to major. Bass matters: the descending
family's opening bass follows degrees 1–7–6–5 (mode-native pitches), while
hovering retains tonic beneath chords that contain it. Dorian's v does not
contain tonic, so that passage changes its bass support. These are original
project policies, not transcriptions or universal composition rules.

## Architecture

`harmonic_behavior.py` contains the bounded mode-native vocabulary and recent
selection policy. `harmony.py` remains the sole chord owner. It receives the
actual shaped theme and resolves the opening head's support, phrase material,
recalls, bass degrees and final cadence before freezing the plan.

The plan records a behavior ID, phrase relations and a chord-member bass degree
for every bar. Composition derives inversions from that plan, realizes nearby
bass octaves, and gives the same phrase segmentation to variation coordination.
Arrangement continues to own gesture selection and complementary hand activity.

Refrain A recovers its complete opening harmony, including a non-tonic start or
ending, and retains its sounded thematic return. The developmental arch keeps
its settled changed-return ending. The ground remains an explicit invariant;
its final foreground now follows its lowered register rather than jumping to
a generic high tonic.

Smooth and shuffle sessions carry four recent behavior IDs. When all families
have occurred, selection prefers the least recently used. Desktop Next retains
the last actually played score across stream resets; speculative prefetches
do not count as listening. CLI passes the same context. Old scores without
behavior metadata remain valid. Handover checks use actual boundary harmony
when present, with a conservative gap before an uncomposed next score.

## Verification and limits

`scripts/verify_harmonic_variety.py` compares emitted root, bass and duration
fingerprints, including fixed-seed/style/form/mode comparisons. Its report is
`docs/audit/harmonic-variety.json`; render evidence is
`docs/audit/harmonic-variety-audio.json`. The palette/rhythm support-return check
permits one weak second-bar attack to be suppressed by safety at an episode
transition; the first bar, bass arrival, pitch palette and gesture family remain
required, and the melodic return is checked exactly.

An exposed tempo-dependent accompaniment filter now compares occupancy on a
reference clock, preserving score attacks when only pace changes. Physical
overlap and hand-span checks still run on the performed result.

This release uses bounded four-bar planning units, explicit compact tails and
bar-level chord changes. It does not add arbitrary phrase lengths, beat-level
chord changes, modulation, melody-only entrances or a general solver. The
recordings establish render safety and provide listening comparisons; listener
preference remains a separate judgment.
