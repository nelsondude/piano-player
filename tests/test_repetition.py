"""Focused regressions for bounded melodic continuation and recall policy."""

import unittest

from piano_player.composition import compose
from piano_player.styles import STYLES
from scripts.audit_blueprints import blueprint_checks, safety_checks


def _motif_signature(piece, bars):
    start = min(bars) * 4
    notes = [note for note in piece["notes"]
             if note["role"] == "motif" and note["bar"] in bars]
    anchor = notes[0]["pitch"] if notes else 0
    return tuple((round(note["beat"] - start, 4), note["pitch"] - anchor)
                 for note in notes)


class RepetitionPolicyTests(unittest.TestCase):
    def test_late_sparse_melody_stays_above_modal_support(self):
        from scripts.audit_blueprints import safety_checks
        piece = compose(2401, 96, style='reverie', blueprint='ground',
                        mode='dorian', tonic=9, coherence=1,
                        customization={key: 1 for key in ('pace', 'texture', 'touch', 'expression')})
        self.assertTrue(safety_checks(piece)['melody_foreground'])

    def test_long_development_units_keep_head_but_change_tail(self):
        for style in STYLES:
            for blueprint in ("developmental_arch", "refrain", "ground"):
                piece = compose(310, 96, style=style, blueprint=blueprint)
                units = {}
                for index, bar in enumerate(piece["bars"]):
                    if "melody_unit" in bar:
                        units.setdefault(bar["melody_unit"], []).append(index)
                self.assertGreaterEqual(len(units), 3, (style, blueprint))
                signatures = [_motif_signature(piece, bars) for bars in units.values()]
                self.assertGreater(len(set(signatures)), 1, (style, blueprint))
                first = signatures[0]
                for signature in signatures[1:]:
                    self.assertEqual(tuple(item[0] for item in signature[:3]),
                                     tuple(item[0] for item in first[:3]),
                                     (style, blueprint))

    def test_policy_survives_all_meters_and_modes(self):
        for blueprint in ("developmental_arch", "refrain", "ground"):
            for style in STYLES:
                for meter in ("4/4", "3/4", "12/8"):
                    for mode in ("minor", "dorian", "mixolydian"):
                        piece = compose(41, 48, style=style, blueprint=blueprint,
                                        meter=meter, mode=mode)
                        self.assertTrue(piece["notes"], (blueprint, style, meter, mode))
                        self.assertEqual(len(piece["bars"]), 48)
                        if blueprint == "ground":
                            self.assertTrue(blueprint_checks(piece)["ground_harmonic_cycle"])
                        self.assertTrue(all(safety_checks(piece).values()),
                                        (blueprint, style, meter, mode))

    def test_required_returns_remain_literal(self):
        for blueprint in ("developmental_arch", "refrain"):
            piece = compose(310, 48, style="flowing", blueprint=blueprint)
            opening_phrase = piece["bars"][0]["phrase"]
            opening = [index for index, bar in enumerate(piece["bars"])
                       if bar["phrase"] == opening_phrase]
            opening_signature = _motif_signature(piece, opening)
            self.assertTrue(blueprint_checks(piece).get("refrain_sounded_return", True))
            recalled = [index for index, bar in enumerate(piece["bars"])
                        if bar["recall"]]
            self.assertTrue(recalled)
            self.assertTrue(any(_motif_signature(piece, [index, index + 1]) == opening_signature
                                for index in recalled if index + 1 < len(piece["bars"])))


if __name__ == "__main__":
    unittest.main()
