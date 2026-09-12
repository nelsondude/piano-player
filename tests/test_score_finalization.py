"""Characterization tests for the private score-finalization seam."""

import copy
import unittest

from piano_player._score_finalization import (
    finalize_generated_notes,
    finalize_performed_score,
    protect_optional_support,
    release_wide_left_hand_spans,
    resolve_same_key_overlaps,
)


def _note(*, pitch, start, duration, role="accompaniment-eighths", velocity=40, bar=0, beat=0,
          grid_time=None):
    return {
        "pitch": pitch,
        "start": start,
        "duration": duration,
        "role": role,
        "velocity": velocity,
        "bar": bar,
        "beat": beat,
        "grid_time": start if grid_time is None else grid_time,
    }


class SameKeyOverlapTests(unittest.TestCase):
    def test_truncates_previous_attack_without_moving_next_attack(self):
        previous = _note(pitch=48, start=0.0, duration=1.0)
        next_attack = _note(pitch=48, start=.5, duration=.25)

        result = resolve_same_key_overlaps([next_attack, previous])

        self.assertEqual(result, [previous, next_attack])
        self.assertEqual(previous["duration"], .488)
        self.assertEqual(next_attack["start"], .5)

    def test_keeps_more_important_simultaneous_attack(self):
        support = _note(pitch=60, start=0.0, duration=.5, role="inner-answer", velocity=90)
        motif = _note(pitch=60, start=0.0, duration=.5, role="motif", velocity=30)

        result = resolve_same_key_overlaps([support, motif])

        self.assertEqual(result, [motif])

    def test_mutable_sequence_adapter_replaces_notes_in_place(self):
        notes = [_note(pitch=60, start=0, duration=.5), _note(pitch=60, start=0, duration=.5,
                                                               role="resolution")]

        returned = finalize_generated_notes(notes)

        self.assertIs(returned, notes)
        self.assertEqual(notes[0]["role"], "resolution")


class PhysicalSpanTests(unittest.TestCase):
    def test_releases_support_before_wide_leap_and_preserves_melodic_event(self):
        held = _note(pitch=40, start=0, duration=2.0)
        leap = _note(pitch=65, start=1.0, duration=1.0)
        lead = _note(pitch=60, start=0, duration=2.0, role="motif")
        piece = {"notes": [held, leap, lead]}

        returned = release_wide_left_hand_spans(piece)

        self.assertIs(returned, piece)
        self.assertEqual(held["duration"], .965)
        self.assertEqual(lead["duration"], 2.0)


class OptionalSupportTests(unittest.TestCase):
    def _piece(self, notes):
        return {
            "customization": {"pace": 0.0},
            "duration": 2.0,
            "bars": [{"start": 0.0}, {"start": 2.0}],
            "pedals": [{"time": 0.0, "value": 127}, {"time": 2.0, "value": 0}],
            "notes": notes,
        }

    def test_moves_tonal_support_down_when_grouped_clearance_is_feasible(self):
        lead = _note(pitch=60, start=0.0, duration=.2, role="motif")
        support = _note(pitch=61, start=.1, duration=.2, role="tonal-support")

        piece = self._piece([lead, support])
        protect_optional_support(piece)

        self.assertEqual([note["pitch"] for note in piece["notes"]], [60, 49])

    def test_removes_optional_note_that_conflicts_through_sustain(self):
        lead = _note(pitch=60, start=0.0, duration=.2, role="motif")
        support = _note(pitch=61, start=.1, duration=.2, role="inner-answer")

        piece = self._piece([lead, support])
        protect_optional_support(piece)

        self.assertEqual(piece["notes"], [lead])

    def test_finalizer_preserves_voicing_then_applies_span_release(self):
        lead = _note(pitch=60, start=0.0, duration=.2, role="motif")
        support = _note(pitch=40, start=0.0, duration=2.0)
        leap = _note(pitch=65, start=1.0, duration=1.0)
        piece = self._piece([lead, support, leap])
        before = copy.deepcopy(piece)

        returned = finalize_performed_score(piece)

        self.assertIs(returned, piece)
        self.assertEqual([n["pitch"] for n in piece["notes"]], [40, 60, 65])
        self.assertEqual(next(n for n in piece["notes"] if n["pitch"] == 40)["duration"], .965)
        self.assertEqual(next(n for n in piece["notes"] if n["pitch"] == 60)["duration"], .2)
        self.assertNotEqual(piece, before)
