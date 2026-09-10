import unittest

from piano_player.blueprints import section_plan
from piano_player.composition import _allocate_story
from piano_player.composition import compose
from scripts.audit_blueprints import blueprint_checks


class RegularGroupingTests(unittest.TestCase):
    def test_long_arches_keep_an_explicit_four_bar_approach_to_apex(self):
        for bars in (32, 48, 49, 64, 72, 96):
            for variant in range(3):
                with self.subTest(bars=bars, variant=variant):
                    allocation = _allocate_story(bars, variant)
                    self.assertEqual(sum(length for _, length in allocation), bars)
                    lengths = dict(allocation)
                    self.assertEqual(lengths["apex"], 1)
                    self.assertEqual((lengths["development"] + lengths["apex"]) % 4, 0)
                    self.assertEqual(lengths["development"] % 4, 3)
                    self.assertGreaterEqual(lengths["development"], 11)
                    self.assertGreaterEqual(lengths["coda"], 4)
                    if bars >= 48:
                        for section, length in allocation:
                            if section not in ("development", "apex", "coda"):
                                self.assertEqual(length % 4, 0, (bars, section, length))
                    if bars % 4:
                        self.assertEqual(lengths["coda"] % 4, bars % 4)

    def test_refrain_episodes_are_four_bar_groups_with_tail_in_coda(self):
        for bars in (24, 32, 48, 49, 64, 72, 96):
            specs = section_plan("refrain", bars)
            lengths = {spec["blueprint_section"]: spec["length"] for spec in specs}
            self.assertEqual(sum(lengths.values()), bars)
            self.assertTrue(all(s["length"] == 4 for s in specs if s["recurrence"] == "A"))
            self.assertEqual(lengths["episode-b"] % 4, 0)
            self.assertEqual(lengths["episode-c"] % 4, 0)
            self.assertGreaterEqual(lengths["episode-b"], 4)
            self.assertGreaterEqual(lengths["episode-c"], 4)
            self.assertEqual(lengths["coda"], 4 + bars % 4)

    def test_ground_body_never_starts_a_partial_cycle(self):
        for bars in (16, 24, 32, 48, 49, 64, 72, 96):
            specs = section_plan("ground", bars)
            self.assertEqual(sum(spec["length"] for spec in specs), bars)
            self.assertTrue(all(spec["length"] == 4 for spec in specs[:-1]))
            self.assertEqual(specs[-1]["blueprint_section"], "subtractive-coda")
            self.assertEqual(specs[-1]["length"], 4 + bars % 4)

    def test_short_ground_register_trajectory_still_peaks_in_middle(self):
        for mode in ("minor", "major", "dorian", "mixolydian"):
            for meter in ("4/4", "3/4", "12/8"):
                with self.subTest(mode=mode, meter=meter):
                    piece = compose(41, 16, style="spacious", meter=meter,
                                    blueprint="ground", mode=mode, tonic=0,
                                    coherence=0,
                                    customization={"texture": 0, "touch": 0, "pace": 0})
                    self.assertTrue(blueprint_checks(piece)["ground_emitted_register_trajectory"])


if __name__ == "__main__":
    unittest.main()
