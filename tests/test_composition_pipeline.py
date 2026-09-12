"""Focused contracts for the pre-realization composition pipeline."""

from dataclasses import FrozenInstanceError
import unittest

from piano_player._composition_pipeline import CompositionRequest, resolve_composition


class CompositionPipelineTests(unittest.TestCase):
    def test_resolves_complete_form_harmony_and_arrangement_contract(self):
        phase = resolve_composition(
            CompositionRequest(seed=42, bars=48, style="flowing", meter="4/4")
        )

        self.assertEqual(len(phase.plan), 48)
        self.assertEqual(len(phase.harmonies), 48)
        self.assertEqual(len(phase.arrangement_plan.accompaniment), 48)
        self.assertGreaterEqual(len(phase.arc), 5)
        self.assertEqual(sum(length for _, length in phase.arc), 48)
        self.assertEqual(phase.total_beats, 192)
        self.assertEqual(phase.plan[0]["harmonic_plan_version"], phase.harmonic_plan.version)

    def test_phase_result_is_frozen_at_the_realization_boundary(self):
        phase = resolve_composition(CompositionRequest(seed=42, bars=16, style="flowing"))

        with self.assertRaises(FrozenInstanceError):
            phase.bars = 17
        with self.assertRaises(TypeError):
            phase.plan[0]["section"] = "coda"

    def test_validation_and_mode_resolution_live_in_the_planner(self):
        with self.assertRaises(ValueError):
            resolve_composition(CompositionRequest(seed=42, bars=15))
        with self.assertRaises(ValueError):
            resolve_composition(CompositionRequest(seed=42, coherence=1.1))

        phase = resolve_composition(
            CompositionRequest(seed=42, bars=16, style="flowing", mode="dorian")
        )
        self.assertEqual(phase.resolved_mode, "dorian")
        self.assertEqual(phase.mode_policy, "dorian")
