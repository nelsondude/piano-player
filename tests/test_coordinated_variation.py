"""Independent emitted-note checks for coordinated melody/harmony variation."""

import copy
import unittest

from piano_player.composition import compose
from scripts.audit_coordinated_variation import audit_piece


class CoordinatedVariationTests(unittest.TestCase):
    def test_exact_regressions_show_coordinated_emitted_variation(self):
        cases = ((1394382657, 64, "developmental_arch", 11),
                 (1604241442, 72, "refrain", 4))
        customization = {"expression": 1.0, "pace": .5158227848101266,
                         "texture": 1.0, "touch": .9229738280747473}
        for seed, bars, blueprint, tonic in cases:
            with self.subTest(seed=seed):
                result = audit_piece(compose(seed, bars, tonic=tonic, style="driving",
                                             blueprint=blueprint, meter="3/4", mode="dorian",
                                             coherence=1, customization=customization))
                self.assertGreaterEqual(len(result["units"]), 2)
                self.assertGreater(result["changing_bass_pairs"], 0)
                self.assertGreater(result["familiar_melody_on_bass_change"], 0)
                self.assertIn("body_register_travel", result)
                self.assertTrue(all(x["octave_or_larger_leaps"] == 0
                                    for x in result["phrase_register_jumps"]
                                    if str(x["phrase"]).startswith("development")))
                self.assertTrue(all(x["first_last_gap"] < 12
                                    for x in result["phrase_register_jumps"]
                                    if str(x["phrase"]).startswith("development")))

    def test_changing_bass_requires_retained_melody(self):
        # A tiny emitted-note fixture makes the contract independent of the
        # current generator's choices while still exercising actual notes.
        piece = {"meter": {"numerator": 4, "denominator": 4}, "bars": [], "notes": []}
        for bar in range(8):
            piece["bars"].append({"section": "development", "phrase": f"p-{bar // 4}",
                                  "root": 0 if bar < 4 else 5})
            piece["notes"].append({"bar": bar, "beat": bar * 4.0,
                                   "pitch": 60 if bar < 4 else 65,
                                   "role": "bass"})
            for offset, pitch in ((0.0, 64), (1.0, 67), (2.0, 65)):
                piece["notes"].append({"bar": bar, "beat": bar * 4.0 + offset,
                                       "pitch": pitch, "role": "motif"})
        baseline = audit_piece(piece)
        self.assertEqual(baseline["changing_bass_pairs"], 1)
        self.assertEqual(baseline["familiar_melody_on_bass_change"], 1)
        broken = copy.deepcopy(piece)
        # Alter every later body's emitted motif pitch and onset so no contour
        # or rhythm prefix can be mistaken for retained familiarity.
        for note in broken["notes"]:
            if note["role"] == "motif" and note["bar"] >= 4:
                note["pitch"] += 7
                note["beat"] += 0.125
        result = audit_piece(broken)
        self.assertIn("no familiar melody across a changing bass cycle", result["failures"])

    def test_register_metric_is_emitted_note_based(self):
        piece = compose(310, 48, style="driving", blueprint="developmental_arch")
        result = audit_piece(piece)
        self.assertIsInstance(result["head_median_pitch"], (int, float))
        self.assertIsInstance(result["tail_median_pitch"], (int, float))
        self.assertGreaterEqual(result["body_register_travel"], 0)

    def test_small_variants_are_allowed_when_bass_cycle_is_stable(self):
        piece = compose(1394382657, 64, style="driving", blueprint="developmental_arch",
                        meter="3/4", mode="dorian", coherence=1)
        result = audit_piece(piece)
        self.assertGreater(result["stable_bass_pairs"], 0)
        stable = [p for p in result["pairs"] if p["same_bass_cycle"]]
        self.assertTrue(any(p["small_variant"] and
                            p["matching_melody_onsets"] >= p["common_melody_notes"] - 2
                            for p in stable))

    def test_pairs_do_not_cross_a_section_seam(self):
        piece = {"meter": {"numerator": 4, "denominator": 4}, "bars": [], "notes": []}
        for bar in range(12):
            section = "development" if bar < 4 or bar >= 8 else "retreat"
            piece["bars"].append({"section": section, "phrase": f"p-{bar // 4}", "root": bar})
            piece["notes"].append({"bar": bar, "beat": bar * 4.0, "pitch": 60 + bar,
                                   "role": "bass"})
            piece["notes"].append({"bar": bar, "beat": bar * 4.0, "pitch": 64,
                                   "role": "motif"})
        result = audit_piece(piece)
        self.assertEqual(result["units"], [u for u in result["units"]
                                            if u["section"] == "development"])
        self.assertEqual(result["pairs"], [])


if __name__ == "__main__":
    unittest.main()
