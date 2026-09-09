# Smooth Journey

The native Journey picker defaults to **Auto · Smooth journey**. It connects
complete original pieces using related keys and modes, a gradual opening
adjustment for pace/touch, and a short breathing space for the previous
piano's resonance. **Shuffle** keeps independent mood choices.

The approach takes inspiration from Camelot harmonic mixing's relatives and
adjacent fifths, but does not claim beat matching or guaranteed consonance.
Dorian and Mixolydian use actual shared notes rather than Camelot labels.

Example seeded route: **F Mixolydian → B-flat major → G minor → G Dorian**.
Modes can repeat later. The last 16 pitch-collection regions also reduce the
weight of repeatedly visited neighborhoods, encouraging compatible exploration.
Recent key/mode history discourages immediate returns;
Mixolydian has a lower continuation weight. Character Auto favors nearby
paces. A fixed Character remains fixed, with tonal variety still available.

## Controls and reproduction

- Native: Journey → Auto · Smooth journey or Shuffle. Stop to change it.
- Native: Mood → Auto, Minor, Major, Dorian, or Mixolydian. A fixed Mood
  keeps that mode for every new piece while Smooth Journey still chooses
  compatible, less-recently-used home keys.
- CLI: `./play --journey smooth --seed 2401`.
- CLI opt-out: `./play --journey shuffle`; a named `--mode` also pins tonality
  and uses the legacy session path.
- Python: `SessionPlanner(seed, journey="smooth")`; supply `previous=score`
  to `next_piece`, compose the returned tonic/mode, then apply `journey.prepare`.
- Scores store planner seed, index, recent tonal history and handover changes.
  Replay uses the stored score; its continuation restores the saved context.

Single-piece `compose` and `render` retain their existing behavior. A smooth
journey depends on its previous score, not just the next piece's seed.

## What changes at a handover

The next opening receives a tempo multiplier bounded to 0.8–1.25 and eases
back to its own tempo over eight bars. Touch shifts by at most eight velocity
units and fades back. Notated pitches, rhythm and form remain intact. Later
phrase tempo values are unchanged. Compound meter uses the dotted-quarter
pulse when comparing pace.

All held keys finish. Sustain releases. The next opening starts 0.55 seconds
after score end when the tonic triads have no cross-chord semitone, or 1.25
seconds when extra decay is warranted. Live output retains the same instrument
instance and its natural tail; MIDI follows the same piece boundary. Desktop
boundaries round up to one audio block (about 46 ms at 44.1 kHz). CLI offline
playback fades only the released tail into the incoming opening.

## Verification and limits

`uv run python -m scripts.verify_journey` passes 324 session-score cases:
three session seeds × three meters × three control levels × twelve pieces.
These check shared palettes, completed note releases, meter clocks, dynamics,
recurrence, hand spans, collisions and pedal clearance.

`uv run python -m scripts.verify_journey --render` produces twelve complete
Noire pieces and nine handover clips using one continuous instrument instance
per clip. Full-piece audio gates and transition non-silence/headroom checks
pass. Maximum full-piece peak is 0.414030. Current score equality, all 21 WAV
hashes, and the saved Noire-state hash were rechecked. Audio and state remain
ignored. Reports: `docs/audit/journey-scores.json` and `journey-renders.json`.

Listen at http://127.0.0.1:8767 while the local preview server runs. Each clip
contains four closing bars and eight opening bars. Listening preference for
these transitions remains an audition question; technical checks do not
establish superiority over Shuffle. Compatibility is a heuristic, particularly
with harmonic-minor leading tones and changing texture. No within-piece
relative-key modulation, pitch shifting, instrument substitution or
beat-synchronized DJ overlap was added.
