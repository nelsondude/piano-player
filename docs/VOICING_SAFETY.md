# Lead/support separation — 10 September 2026

The user asks for general prevention of accidental conflicting notes, especially
notes a semitone apart played close together. The earlier harmonic-context fix
already applies globally, but covers minor-dominant spelling, terminal notes and
crest pedal release, not every voicing conflict.

The new shared post-performance stage in piano_player/voicing.py calculates note
sustain through MIDI CC64. Optional accompaniment, added melody-harmony,
inner-answer and tonal-support voices are checked against motif, resolution and
appoggiatura notes. A direct semitone sustained for at least 120 ms in a common
slow-Pace reference is treated conservatively as a voicing conflict. This threshold
is a product heuristic, not a universal rule of music. Using the slow reference
avoids changing the selected notes merely because Pace changes whether a short
key catches the pedal. A 54-case slow/fast comparison preserves pitch/beat/role.

Conflicting optional tones are omitted. Harmony-defining tonal-support notes are
moved down an octave as a group when key clearance and hand span permit it;
otherwise the conflicting optional note is omitted. Melody notes, bass notes,
explicit suspensions and written ornament pitches are not rewritten by this
stage. The common composition return paths apply it after meter, character
voicing and expression, so every character, form and mode gets the safeguard.
Archived scores remain their own replay source.

## Evidence

- 158 Python tests pass, including independently simulated note-on/note-off/CC64
  regressions, protected melody, tonic quality and hand-span checks.
- 864-case score matrix: zero new regressions; the same three existing Reverie
  colour cases remain. Evidence: docs/audit/voicing-matrix.json.
- 216 matched compositions (six characters, three forms, four modes, three
  seed/meter pairs): 737 lead/support semitone overlaps lasting at least 120 ms
  before the guard, zero afterward. Every lead-note dictionary is unchanged.
  Evidence: docs/audit/voicing-comparison.json; run `uv run python -m scripts.audit_voicing`.
- Six full Noire renders (three before/after pairs) pass and the final generated
  scores match the saved after renders. Evidence: docs/audit/voicing-audio.json.

Matched listening excerpts, original dynamics without loudness normalization:

| Character/form | Before | After |
|---|---|---|
| Reverie ground, 12/8 | [Before](/Users/alex/Documents/ChatGPT/piano-player/renders/voicing-safety/reverie-before-excerpt.wav) | [After](/Users/alex/Documents/ChatGPT/piano-player/renders/voicing-safety/reverie-after-excerpt.wav) |
| Driving refrain, 4/4 | [Before](/Users/alex/Documents/ChatGPT/piano-player/renders/voicing-safety/driving-before-excerpt.wav) | [After](/Users/alex/Documents/ChatGPT/piano-player/renders/voicing-safety/driving-after-excerpt.wav) |
| Spacious arch, 3/4 | [Before](/Users/alex/Documents/ChatGPT/piano-player/renders/voicing-safety/spacious-before-excerpt.wav) | [After](/Users/alex/Documents/ChatGPT/piano-player/renders/voicing-safety/spacious-after-excerpt.wav) |

## Limits

This is not a blanket semitone ban or a guarantee of consonance. Sequential
melodic half steps, written suspensions/ornaments, bass relationships and
intervals wider than a direct semitone are outside this guard. The MIDI model
accounts for pedal-delayed note release, not Noire's acoustic decay or perceived
roughness. The user still judges whether the musical result is better.
MIDI sustain semantics were checked against [Cycling '74's sustain documentation](https://docs.cycling74.com/reference/sustain/).

Production build/install completed successfully. All 24 installed Python modules
match the workspace, and Noire's instrument state is unchanged. Restart an already
open app to load the updated engine for new tracks.
