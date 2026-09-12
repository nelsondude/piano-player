"""Focused contracts for phrase intent/event planning."""

import unittest

from piano_player._composition_pipeline import CompositionRequest, resolve_composition
from piano_player._phrase_realization import plan_phrase_realization


class PhraseRealizationPlanTests(unittest.TestCase):
    def _resolve(self):
        return resolve_composition(CompositionRequest(seed=42, bars=48, style="flowing"))

    def test_returns_frozen_event_payload_and_selected_intents(self):
        phase = self._resolve()
        plan = [dict(item) for item in phase.plan]
        groups = {}
        for item in plan:
            groups.setdefault(item["phrase"], []).append(item)

        result = plan_phrase_realization(
            plan=plan,
            phrase_groups=groups,
            theme=dict(phase.theme),
            profile=phase.profile,
            recalls=phase.recalls,
            harmonies=phase.harmonies,
            tonic_pc=phase.tonic_pc,
            scale=phase.scale,
            total_source_beats=phase.total_source_beats,
            bars=phase.bars,
            seed=phase.seed,
        )

        self.assertTrue(result.opening_phrase)
        self.assertIsInstance(result.inner_answer_bars, tuple)
        first_bar_events = next(iter(result.phrase_events.values()))
        with self.assertRaises(TypeError):
            first_bar_events[0]["beat"] = 99

    def test_same_seed_repeats_optional_gesture_decisions(self):
        phase = self._resolve()

        def build():
            plan = [dict(item) for item in phase.plan]
            groups = {}
            for item in plan:
                groups.setdefault(item["phrase"], []).append(item)
            return plan_phrase_realization(
                plan=plan,
                phrase_groups=groups,
                theme=dict(phase.theme),
                profile=phase.profile,
                recalls=phase.recalls,
                harmonies=phase.harmonies,
                tonic_pc=phase.tonic_pc,
                scale=phase.scale,
                total_source_beats=phase.total_source_beats,
                bars=phase.bars,
                seed=phase.seed,
            )

        a, b = build(), build()
        self.assertEqual(a, b)

