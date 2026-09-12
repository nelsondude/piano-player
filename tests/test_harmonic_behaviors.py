"""Contracts for connected, mode-native harmonic behavior selection."""
import unittest

from piano_player.composition import _alternative_story_plan
from piano_player.harmonic_behavior import BEHAVIORS, choose_behavior, recipe
from piano_player.harmony import plan_harmony
from piano_player.styles import STYLES


class HarmonicBehaviorTests(unittest.TestCase):
    def test_selection_is_stable_and_avoids_recent_ids(self):
        for mode in ("minor", "major", "dorian", "mixolydian"):
            selected = choose_behavior(19, mode)
            self.assertIn(selected, BEHAVIORS)
            self.assertEqual(selected, choose_behavior(19, mode))
            self.assertNotEqual(selected, choose_behavior(19, mode, recent=(selected,)))
            self.assertEqual("rocking", choose_behavior(0, mode, requested="rocking"))

    def test_all_families_have_distinct_mode_native_sentences(self):
        for mode in ("minor", "major", "dorian", "mixolydian"):
            sentences = {behavior: recipe(mode, behavior, "departure")
                         for behavior in BEHAVIORS}
            self.assertEqual(len(set(sentences.values())), len(BEHAVIORS))
            # The recipes are scale-degree chords, and every selected approach
            # is valid in the mode's authored vocabulary.
            for behavior in BEHAVIORS:
                self.assertEqual(4, len(recipe(mode, behavior, "prepare")))

    def test_plan_connects_one_behavior_through_roles_and_bass_membership(self):
        form = _alternative_story_plan("refrain", 88, STYLES["driving"])
        for behavior in BEHAVIORS:
            result = plan_harmony(form, mode="dorian", blueprint="refrain",
                                  seed=17, coherence=1, character="driving",
                                  behavior=behavior,
                                  theme={"degrees": (0, 2, 4, 2)})
            self.assertEqual(behavior, result.behavior)
            self.assertEqual(len(result.chords), len(result.bass_degrees))
            self.assertTrue(all(0 <= degree < 7 for degree in result.bass_degrees))
            self.assertTrue(all((bass - chord.degree) % 7 in (0, 2, 4)
                                for bass, chord in zip(result.bass_degrees, result.chords)))
            self.assertTrue(all(behavior in phrase.pattern for phrase in result.phrases))
            self.assertTrue(any(chord.degree != 0 for chord in result.chords[:4]))

    def test_ground_is_invariant_and_outside_behavior_vocabulary(self):
        form = _alternative_story_plan("ground", 48, STYLES["driving"])
        result = plan_harmony(form, mode="mixolydian", blueprint="ground",
                              seed=17, coherence=1, character="driving",
                              behavior="descending")
        self.assertEqual("ground", result.behavior)
        self.assertTrue(all(bass == chord.degree
                            for bass, chord in zip(result.bass_degrees[:-2], result.chords[:-2])))


if __name__ == "__main__":
    unittest.main()
