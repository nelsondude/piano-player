import json
import unittest
from dataclasses import FrozenInstanceError

from piano_player.score import (
    Beat, BeatDuration, MidiPitch, MidiVelocity, PedalEvent, PerformedNote,
    Seconds, SecondsDuration, TempoBpm,
)
from piano_player.score_clock import ScoreClock, TempoPoint


class ScoreValueTests(unittest.TestCase):
    def test_domain_scalars_validate_and_are_immutable(self):
        self.assertEqual(float(Beat(1)), 1.0)
        self.assertEqual(int(MidiPitch(60)), 60)
        with self.assertRaises(ValueError):
            Beat(-0.01)
        with self.assertRaises(ValueError):
            TempoBpm(0)
        with self.assertRaises(ValueError):
            MidiVelocity(128)
        with self.assertRaises(TypeError):
            MidiPitch(60.5)
        with self.assertRaises(FrozenInstanceError):
            Beat(1).value = 2

    def test_performed_note_round_trips_legacy_json_and_extensions(self):
        record = {
            "pitch": 60, "velocity": 72, "beat": 1.25, "duration": .4,
            "start": .91, "grid_time": .9, "role": "motif", "bar": 2,
            "voice": "lead", "melodic_gesture": "turn",
        }
        note = PerformedNote.from_dict(record)
        self.assertEqual(note.to_dict(), record)
        self.assertEqual(json.loads(json.dumps(note.to_dict())), record)
        with self.assertRaises(TypeError):
            note.metadata["voice"] = "bass"

    def test_pedal_event_round_trip(self):
        event = PedalEvent(Seconds(.5), 127)
        self.assertEqual(event.to_dict(), {"time": .5, "value": 127})


class ScoreClockTests(unittest.TestCase):
    def test_constant_tempo_clock(self):
        clock = ScoreClock.from_tempo_map([{"beat": 0, "bpm": 60}], end_beat=4)
        self.assertEqual(clock.duration, Seconds(4))
        self.assertEqual(clock.seconds_at(2), Seconds(2))
        self.assertEqual(clock.beat_at(Seconds(3)), Beat(3))
        self.assertEqual(clock.duration_between(1, BeatDuration(1.5)), Seconds(1.5))

    def test_piecewise_tempo_boundary_is_reversible(self):
        clock = ScoreClock((TempoPoint(Beat(0), TempoBpm(60)),
                            TempoPoint(Beat(2), TempoBpm(120))), Beat(4))
        self.assertEqual(clock.seconds_at(2), Seconds(2))
        self.assertEqual(clock.seconds_at(4), Seconds(3))
        self.assertEqual(clock.beat_at(Seconds(2.5)), Beat(3))
        self.assertEqual(clock.tempo_at(2), TempoBpm(120))
        self.assertEqual(clock.to_tempo_map(), [{"beat": 0.0, "bpm": 60.0},
                                                 {"beat": 2.0, "bpm": 120.0}])

    def test_queries_clamp_and_remapping_uses_score_position(self):
        slow = ScoreClock.from_tempo_map([{"beat": 0, "bpm": 60}], end_beat=4)
        fast = ScoreClock.from_tempo_map([{"beat": 0, "bpm": 120}], end_beat=4)
        self.assertEqual(slow.seconds_at(-10), Seconds(0))
        self.assertEqual(slow.beat_at(100), Beat(4))
        self.assertEqual(slow.remap_seconds_to(Seconds(2), fast), Seconds(1))
        with self.assertRaises(TypeError):
            slow.seconds_at(Seconds(1))
        with self.assertRaises(TypeError):
            slow.beat_at(Beat(1))

    def test_tempo_map_rejects_non_monotonic_points(self):
        with self.assertRaises(ValueError):
            ScoreClock.from_tempo_map([{"beat": 1, "bpm": 60}])
        with self.assertRaises(ValueError):
            ScoreClock.from_tempo_map([{"beat": 0, "bpm": 60}, {"beat": 0, "bpm": 80}])

    def test_clock_matches_the_existing_composer_tempo_map(self):
        from piano_player.composition import compose

        piece = compose(741, bars=24, tonic=9)
        clock = ScoreClock.from_tempo_map(piece["tempo_map"], end_beat=len(piece["tempo_map"]))
        self.assertAlmostEqual(clock.duration.value, piece["duration"], places=5)
        self.assertLess(max(abs(clock.seconds_at(note["beat"]).value - note["grid_time"])
                           for note in piece["notes"]), 1e-5)

    def test_piece_adapter_uses_the_complete_tempo_map(self):
        piece = {"tempo_map": [{"beat": 0, "bpm": 60}, {"beat": 1, "bpm": 120}]}
        clock = ScoreClock.from_piece(piece)
        self.assertEqual(clock.end_beat, Beat(2))
        self.assertEqual(clock.duration, Seconds(1.5))
