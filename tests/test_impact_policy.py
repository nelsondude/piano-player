import unittest

from piano_player.impact import phrase_operation, register_shift, support_event
from piano_player.styles import STYLES


class ImpactPolicyTests(unittest.TestCase):
    def test_development_cycles_transformations_and_returns_to_its_head(self):
        operations = [phrase_operation("development", index, "fragment") for index in range(8)]
        self.assertEqual(operations[:4], ["statement", "fragment", "sequence", "inversion"])
        self.assertEqual(operations[0], operations[4])
        self.assertEqual(phrase_operation("release", 2, "augmentation"), "augmentation")

    def test_opening_and_pre_apex_leave_headroom(self):
        for style in STYLES.values():
            opening = [support_event(style, "question", 0, 2, index, float(index)) for index in range(5)]
            crest_breath = [support_event(style, "development", 3, 4, index, float(index)) for index in range(5)]
            self.assertLess(sum(opening), len(opening), style.name)
            self.assertEqual(sum(crest_breath), 1, style.name)
            self.assertTrue(support_event(style, "release", 0, 2, 0, 0.0), style.name)

    def test_profiles_have_distinct_register_trajectories_beyond_tempo(self):
        trajectories = {
            name: tuple(register_shift(name, "development", local, 5) for local in range(5))
            for name in STYLES
        }
        self.assertEqual(len(set(trajectories.values())), len(trajectories))
        for name, trajectory in trajectories.items():
            self.assertLess(trajectory[0], register_shift(name, "apex", 0, 1), name)
        self.assertGreater(register_shift("unfolding", "development", 4, 5)
                           - register_shift("unfolding", "development", 0, 5), 10)
        self.assertGreaterEqual(register_shift("lyrical", "question", 0, 1), 0)
        self.assertLess(register_shift("spacious", "question", 0, 1), 0)

    def test_actual_return_keeps_opening_head_interval_across_profiles(self):
        from piano_player.composition import compose
        for style in STYLES:
            for seed in range(310, 320):
                piece = compose(seed, style=style)
                intervals = []
                for section in ("question", "changed_return"):
                    head = [n for n in piece["notes"] if n["role"] == "motif"
                            and piece["bars"][n["bar"]]["section"] == section][:2]
                    intervals.append(head[1]["pitch"] - head[0]["pitch"])
                self.assertEqual(*intervals, (style, seed))

    def test_unknown_styles_are_rejected(self):
        with self.assertRaises(ValueError):
            register_shift("unknown", "apex", 0, 1)


if __name__ == "__main__":
    unittest.main()
