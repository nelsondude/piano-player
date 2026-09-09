import unittest

from piano_player.session import SessionPlanner
from piano_player.styles import STYLES


class SessionPlannerTests(unittest.TestCase):
    def test_plan_is_reproducible_from_seed_index_and_context(self):
        planner = SessionPlanner(2841)
        first = planner.next_piece(0, None, None)
        self.assertEqual(first, SessionPlanner(2841).next_piece(0, None, None))
        self.assertEqual(first["tonic"], None)
        self.assertEqual(first["metadata"]["key_relation"], "composer_selected_opening_key")

    def test_automatic_session_changes_adjacent_styles_and_tonics(self):
        planner = SessionPlanner(91)
        previous_tonic, previous_style = 0, None
        plans = []
        for index in range(24):
            plan = planner.next_piece(index, previous_tonic, previous_style)
            plans.append(plan)
            self.assertNotEqual(plan["style"], previous_style)
            self.assertNotEqual(plan["tonic"], previous_tonic)
            self.assertIn(plan["style"], STYLES)
            self.assertIn(plan["bars"], {
                "spacious": (32, 40, 48),
                "lyrical": (40, 48, 56),
                "flowing": (48, 56, 64, 72),
                "driving": (64, 72, 80, 88, 96),
                "unfolding": (48, 56, 64),
                "reverie": (40, 48, 56),
            }[plan["style"]])
            self.assertIn(plan["metadata"]["key_relation"], {
                "upward_mediant", "downward_mediant", "subdominant", "dominant"
            })
            previous_tonic, previous_style = plan["tonic"], plan["style"]
        self.assertGreater(len({plan["style"] for plan in plans}), 2)
        self.assertGreater(len({plan["bars"] for plan in plans}), 2)

    def test_explicit_style_and_length_are_preserved(self):
        planner = SessionPlanner(12, bars=36, style="spacious")
        plan = planner.next_piece(4, 7, "driving")
        self.assertEqual(plan["style"], "spacious")
        self.assertEqual(plan["bars"], 36)
        self.assertEqual(plan["metadata"]["style_source"], "explicit")
        self.assertEqual(plan["metadata"]["length_source"], "fixed")

    def test_fixed_mood_is_preserved_while_smooth_journey_moves_keys(self):
        for mood in ("minor", "major", "dorian", "mixolydian"):
            planner = SessionPlanner(2401, journey="smooth", mode=mood)
            previous = None
            pairs = []
            for index in range(12):
                plan = planner.next_piece(index, previous["tonic"] if previous else None,
                                          previous["character"] if previous else None,
                                          previous=previous)
                self.assertEqual(plan["mode"], mood)
                self.assertIsNotNone(plan["tonic"])
                pairs.append((plan["tonic"], plan["mode"]))
                previous = {"tonic": plan["tonic"], "mode": plan["mode"],
                            "character": plan["style"], "journey": {"recent": [], "regions": []}}
            self.assertGreater(len(set(pairs)), 2)

    def test_invalid_inputs_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "Unknown style"):
            SessionPlanner(1, style="waltz")
        with self.assertRaisesRegex(ValueError, "at least 16"):
            SessionPlanner(1, bars=12)
        with self.assertRaisesRegex(ValueError, "Unknown mode"):
            SessionPlanner(1, mode="chromatic")
        with self.assertRaisesRegex(ValueError, "non-negative"):
            SessionPlanner(1).next_piece(-1, None, None)
