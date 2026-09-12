"""Black-box tests for the whole-piece harmonic-variety audit."""

import unittest

from scripts.verify_harmonic_variety import audit_piece


def _piece(*, tonic=0, transpose=0, blueprint="developmental_arch"):
    # The roots and bass degrees are deliberately supplied as emitted score
    # evidence.  No planner table is imported by these tests.
    roots = [0, 0, 3, 4, 0, 0, 3, 4, 4, 1, 1, 0, 4, 3, 4, 0]
    bass = [0, 0, 3, 4, 0, 0, 5, 4, 3, 2, 1, 0, 4, 3, 4, 0]
    bars = [{"root": (tonic + (0, 0, 5, 7, 0, 0, 5, 7, 7, 2, 2, 0, 7, 5, 7, 0)[i]) % 12,
             "chord": "I", "section": "opening" if i < 4 else
                       "development" if i < 12 else "changed_return" if i < 15 else "coda",
             "blueprint_section": "opening" if i < 4 else
                                  "development" if i < 12 else "changed_return" if i < 15 else "coda",
             "start": float(i), "end": float(i + 1)} for i in range(16)]
    notes = [{"bar": i, "beat": float(i * 4), "pitch": 48 + ((tonic + degree) % 12),
              "role": "bass", "start": float(i), "duration": .5, "velocity": 50}
             for i, degree in enumerate(bass)]
    return {"seed": 7, "tonic": tonic, "mode": "major", "blueprint": blueprint,
            "bars": bars, "notes": notes, "pedals": [],
            "harmonic_identity": {"behavior": "rocking", "version": 1,
                                   "recent_behaviors": [], "opening_roots": roots,
                                   "bass_degrees": bass},
            "duration": 16, "meter": {"numerator": 4, "denominator": 4}}


class HarmonicVarietyAuditTests(unittest.TestCase):
    def test_root_and_bass_fingerprints_are_transposition_independent(self):
        first = audit_piece(_piece(tonic=0), include_legacy=False)
        transposed = audit_piece(_piece(tonic=5), include_legacy=False)
        self.assertEqual(first["opening"]["roots"], transposed["opening"]["roots"])
        self.assertEqual(first["bass_degrees"], transposed["bass_degrees"])
        self.assertEqual(first["harmonic_rhythm"], transposed["harmonic_rhythm"])

    def test_reports_duration_runs_and_repeated_opening_as_evidence(self):
        result = audit_piece(_piece(), include_legacy=False)
        self.assertEqual([run["length"] for run in result["root_runs"]], [2, 1, 1, 2, 1, 2, 2, 1, 1, 1, 1, 1])
        self.assertTrue(result["opening"]["repeats_first4"])
        self.assertFalse(result["opening"]["repeats_first8"])
        self.assertEqual(len(result["bass_contour"]), 16)
        self.assertEqual(len(result["bass_transitions"]), 15)

    def test_forced_behavior_mismatch_is_precisely_diagnosed(self):
        result = audit_piece(_piece(), expected_behavior="descending", include_legacy=False)
        failure = next(item for item in result["failures"] if item["code"] == "forced_behavior_mismatch")
        self.assertEqual(failure["expected"], "descending")
        self.assertEqual(failure["actual"], "rocking")
        self.assertFalse(result["passed"])

    def test_ground_recurrence_is_a_reported_case_without_a_variety_gate(self):
        result = audit_piece(_piece(blueprint="ground"), include_legacy=False)
        self.assertTrue(result["checks"]["ground_excluded_from_variation_gates"])
        self.assertTrue(result["opening"]["repeats_first4"])
        self.assertFalse(any("distinct" in failure["code"] for failure in result["failures"]))


if __name__ == "__main__":
    unittest.main()
