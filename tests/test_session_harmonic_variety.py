import copy
import unittest

from piano_player.composition import compose
from piano_player.journey import prepare, transition_gap
from piano_player.session import SessionPlanner, recent_harmonic_behaviors


class HarmonicSessionHistoryTests(unittest.TestCase):
    def test_archived_scores_without_identity_have_empty_history(self):
        self.assertEqual(recent_harmonic_behaviors({"tonic": 0, "mode": "minor"}), ())
        self.assertEqual(recent_harmonic_behaviors(None), ())

    def test_identity_history_is_bounded_and_current_identity_is_recovered(self):
        score = {
            "harmonic_identity": {
                "behavior": "late-arrival",
                "recent_behaviors": [
                    "question-route", "rocking-bass", "question-route",
                    "held-opening", "descending-bass", "late-arrival",
                ],
            }
        }
        self.assertEqual(
            recent_harmonic_behaviors(score),
            ("question-route", "held-opening", "descending-bass", "late-arrival"),
        )

    def test_legacy_root_history_and_dict_entries_are_accepted(self):
        score = {
            "recent_behaviors": ["held-opening", {"id": "rocking-bass"}, None],
            "harmonic_identity": {"behavior": "rocking-bass"},
        }
        self.assertEqual(recent_harmonic_behaviors(score), ("held-opening", "rocking-bass"))

    def test_planner_carries_previous_identity_for_both_journey_policies(self):
        previous = {
            "tonic": 7,
            "mode": "minor",
            "character": "flowing",
            "harmonic_identity": {
                "behavior": "descending-bass",
                "recent_behaviors": ["held-opening", "rocking-bass", "descending-bass"],
            },
        }
        for journey in ("shuffle", "smooth"):
            planner = SessionPlanner(91, journey=journey)
            plan = planner.next_piece(1, previous["tonic"], previous["character"], previous=previous)
            self.assertEqual(plan["recent_behaviors"], ("held-opening", "rocking-bass", "descending-bass"))
            self.assertEqual(plan["style"], SessionPlanner(91, journey=journey).next_piece(
                1, previous["tonic"], previous["character"], previous=previous
            )["style"])

    def test_prepare_deep_copies_identity_and_keeps_history_outside_journey(self):
        previous = {
            "tonic": 0,
            "mode": "minor",
            "bars": [{"root": 0, "start": 0.0, "end": 1.0}],
            "notes": [],
            "pedals": [],
            "tempo_map": [{"bpm": 80}],
            "duration": 1.0,
        }
        piece = {
            "tonic": 5,
            "mode": "minor",
            "harmonic_identity": {
                "behavior": "rocking-bass",
                "version": 1,
                "recent_behaviors": ["held-opening", "rocking-bass"],
            },
            "bars": [{"root": 5, "start": 0.0, "end": 1.0}],
            "notes": [],
            "pedals": [],
            "tempo_map": [{"bpm": 80}],
            "duration": 1.0,
            "meter": {"numerator": 4, "denominator": 4},
        }
        original_identity = copy.deepcopy(piece["harmonic_identity"])
        prepared = prepare(piece, None, {"tonic": 5, "mode": "minor"}, 91, 0)
        self.assertEqual(prepared["harmonic_identity"], original_identity)
        self.assertIsNot(prepared["harmonic_identity"], piece["harmonic_identity"])

    def test_transition_gap_uses_saved_boundary_support_before_tonic_fallback(self):
        previous = {
            "tonic": 0,
            "mode": "major",
            "bars": [{"root": 0}, {"harmonic_pitch_classes": [1, 5, 8]}],
        }
        following = {
            "tonic": 7,
            "mode": "major",
            "bars": [{"harmonic_pitch_classes": [0, 4, 7]}],
        }
        # The saved supports have semitone rub (1 against 0), regardless of
        # the score-level tonic pair, and therefore request the longer decay.
        self.assertEqual(transition_gap(previous, following), 1.25)
        # A planner decision has no composed opening bar yet, so the caller
        # cannot know whether a selected behavior starts away from tonic.
        self.assertEqual(transition_gap({"tonic": 0, "mode": "major"}, {"tonic": 0, "mode": "major"}), 1.25)

    def test_transition_gap_reconstructs_old_mode_native_chord_quality(self):
        # A major-mode vi bar is A minor, whose C can rub against the next
        # opening's B.  A root-only major-triad approximation would miss this.
        previous = {
            "tonic": 0,
            "mode": "major",
            "bars": [{"root": 9, "chord": "vi"}],
        }
        following = {
            "tonic": 0,
            "mode": "major",
            "bars": [{"root": 11, "chord": "vii"}],
        }
        self.assertEqual(transition_gap(previous, following), 1.25)

    def test_composed_sequence_uses_planner_history_to_change_behavior(self):
        planner = SessionPlanner(2401, bars=24, style="flowing", mode="major")
        first_plan = planner.next_piece(0, None, None)
        first = compose(2401, first_plan["bars"], tonic=first_plan["tonic"],
                        style=first_plan["style"], mode=first_plan["mode"],
                        recent_behaviors=first_plan["recent_behaviors"])
        second_plan = planner.next_piece(1, first["tonic"], first["character"], previous=first)
        second = compose(2402, second_plan["bars"], tonic=second_plan["tonic"],
                         style=second_plan["style"], mode=second_plan["mode"],
                         recent_behaviors=second_plan["recent_behaviors"])

        first_id = first["harmonic_identity"]
        second_id = second["harmonic_identity"]
        self.assertNotEqual(first_id["behavior"], second_id["behavior"])
        self.assertEqual(second_plan["recent_behaviors"][-1], first_id["behavior"])
        self.assertEqual(second_id["recent_behaviors"][-1], second_id["behavior"])
        self.assertLessEqual(len(second_id["recent_behaviors"]), 4)

    def test_fixed_mode_and_style_still_cycle_harmonic_behaviors(self):
        for journey in ("shuffle", "smooth"):
            planner = SessionPlanner(2401, bars=24, style="flowing",
                                     journey=journey, mode="minor")
            previous = None
            behaviors = []
            for index in range(12):
                plan = planner.next_piece(
                    index,
                    previous["tonic"] if previous else None,
                    previous["character"] if previous else None,
                    previous=previous,
                )
                piece = compose(
                    2401 + index,
                    plan["bars"],
                    tonic=plan["tonic"],
                    style=plan["style"],
                    mode=plan["mode"],
                    recent_behaviors=plan["recent_behaviors"],
                )
                if journey == "smooth":
                    piece = prepare(piece, previous, plan["journey"], planner.seed, index)
                self.assertEqual(piece["mode"], "minor")
                self.assertEqual(piece["character"], "flowing")
                behaviors.append(piece["harmonic_identity"]["behavior"])
                previous = piece

            self.assertGreaterEqual(len(set(behaviors)), 4)
            self.assertTrue(all(a != b for a, b in zip(behaviors, behaviors[1:])))


if __name__ == "__main__":
    unittest.main()
