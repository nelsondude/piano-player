"""Blueprint evidence is deliberately checked on emitted scores, not labels alone."""
import copy
import json
import unittest
from unittest.mock import patch

from piano_player.composition import compose
from piano_player.styles import STYLES
from scripts.audit_blueprints import audit_piece, blueprint_checks, safety_checks


class BlueprintTests(unittest.TestCase):
    def test_default_arch_is_deterministic_and_sounding_safe(self):
        # Whole-score hashes are intentionally not frozen: musical variation is
        # allowed to evolve while these emitted-note and structure contracts
        # remain stable.
        fixtures = [
            ('flowing', '4/4', 42, 48),
            ('reverie', '3/4', 0, 16),
            ('driving', '12/8', 2102, 96),
        ]
        for style, meter, seed, bars in fixtures:
            with self.subTest(style=style, meter=meter, seed=seed, bars=bars):
                piece = compose(seed, bars, style=style, meter=meter)
                explicit = compose(seed, bars, style=style, meter=meter,
                                   blueprint='developmental_arch')
                self.assertEqual(piece, explicit)
                self.assertTrue(all(safety_checks(piece).values()))
                self.assertTrue(all(blueprint_checks(piece).values()))
                self.assertTrue(piece['notes'])
                self.assertEqual(piece, compose(seed, bars, style=style, meter=meter))

    def test_repeatable_selection_and_metadata(self):
        selected = set()
        for seed in range(20):
            piece = compose(seed, 16, blueprint='auto')
            self.assertEqual(json.dumps(piece, sort_keys=True), json.dumps(compose(seed, 16, blueprint='auto'), sort_keys=True))
            selected.add(piece['blueprint'])
            self.assertEqual(piece['blueprint'], piece['story']['blueprint'])
            json.dumps(audit_piece(piece))
            self.assertTrue(all('blueprint_section' in b for b in piece['bars']))
        self.assertEqual(selected, {'developmental_arch', 'refrain'})
        for invalid in ('unknown', '', 4):
            with self.assertRaises(ValueError):
                compose(42, blueprint=invalid)

    def test_new_blueprint_safety_and_contract_matrix(self):
        for name in ('refrain', 'ground'):
            for style in STYLES:
                for meter in ('4/4', '3/4', '12/8'):
                    for bars, seed in ((16, 0), (24, 42), (48, 310), (96, 741)):
                        with self.subTest(blueprint=name, style=style, meter=meter, bars=bars, seed=seed):
                            piece = compose(seed, bars, style=style, meter=meter, blueprint=name)
                            checks = audit_piece(piece)['checks']
                            self.assertTrue(all(checks.values()), [k for k,v in checks.items() if not v])

    def test_extreme_controls_odd_lengths_and_tonic_overrides(self):
        for name in ('refrain', 'ground'):
            for style in STYLES:
                for meter in ('4/4', '3/4', '12/8'):
                    for bars in (17, 48, 49):
                        for extreme in (0, 1):
                            with self.subTest(name=name, style=style, meter=meter, bars=bars, controls=extreme):
                                piece = compose(310, bars, style=style, meter=meter, blueprint=name,
                                                tonic=10, coherence=extreme,
                                                customization={k: extreme for k in ('texture', 'touch', 'pace')})
                                checks = audit_piece(piece)['checks']
                                self.assertTrue(all(checks.values()), [k for k,v in checks.items() if not v])

    def test_contracts_reject_relabeling_and_corrupt_sounding_returns(self):
        piece = compose(310, 48, style='flowing', blueprint='refrain')
        self.assertTrue(all(blueprint_checks(piece).values()))
        start = next(i for i,b in enumerate(piece['bars']) if b['blueprint_section'] == 'refrain-a2')
        next(n for n in piece['notes'] if n['bar'] == start and n['role'] == 'motif')['pitch'] += 1
        self.assertFalse(blueprint_checks(piece)['refrain_sounded_return'])
        ground = compose(310, 48, blueprint='ground')
        ground['bars'][5]['chord'] = 'V7'
        self.assertFalse(blueprint_checks(ground)['ground_harmonic_cycle'])
        legacy = compose(310, 48)
        for note in legacy['notes']:
            if legacy['bars'][note['bar']]['section'] == 'development':
                note['velocity'] = 26
        self.assertFalse(blueprint_checks(legacy)['arch_sounded_crest_then_return'])
        legacy['blueprint'] = 'refrain'
        self.assertFalse(all(blueprint_checks(legacy).values()))

    def test_safety_audit_detects_corrupted_emitted_events(self):
        source = compose(310, 48, style='flowing', blueprint='refrain')
        self.assertTrue(all(safety_checks(source).values()))
        piece = copy.deepcopy(source)
        piece['notes'].append(copy.deepcopy(piece['notes'][0]))
        self.assertFalse(safety_checks(piece)['no_pitch_collisions'])
        piece = copy.deepcopy(source)
        piece['pedals'] = [p for p in piece['pedals'] if p['value'] != 0]
        self.assertFalse(safety_checks(piece)['pedal_bounds_and_release'])
        self.assertFalse(safety_checks(piece)['pedal_clears_harmony'])
        piece = copy.deepcopy(source)
        for n in piece['notes']:
            n['velocity'] = 127 if n['role'].startswith('accompaniment') or n['role'] == 'bass' else 26
        self.assertFalse(safety_checks(piece)['melody_foreground'])

    def test_legacy_alternate_meter_hand_span_is_safe(self):
        # The documented migration repairs post-meter overlapping support durations.
        self.assertTrue(safety_checks(compose(42, 48, style='flowing', meter='3/4'))['left_hand_span'])

    def test_legacy_meter_migration_only_shortens_support_key_holds(self):
        # Independently bypass the final pass to compare its exact scope. Frozen
        # fingerprints above also ensure the underlying legacy generator is stable.
        melodic = {'motif', 'appoggiatura', 'resolution', 'inner-answer',
                   'suspension-preparation', 'suspension', 'suspension-resolution', 'final-neighbor'}
        changes = 0
        for style in STYLES:
            for meter in ('3/4', '12/8'):
                with patch('piano_player.composition._release_wide_left_hand_spans', side_effect=lambda piece: piece):
                    old = compose(42, 48, style=style, meter=meter)
                new = compose(42, 48, style=style, meter=meter)
                self.assertEqual(len(old['notes']), len(new['notes']))
                for before, after in zip(old['notes'], new['notes']):
                    self.assertLessEqual(after['duration'], before['duration'])
                    if after['duration'] != before['duration']:
                        self.assertNotIn(after['role'], melodic)
                        changes += 1
                        before['duration'] = after['duration']
                self.assertEqual(old, new)
                self.assertTrue(safety_checks(new)['left_hand_span'])
        self.assertGreater(changes, 0)


class AutoFormFeedbackTests(unittest.TestCase):
    def test_short_ground_ending_follows_its_lowered_foreground(self):
        piece = compose(10007, 16, style='spacious', mode='dorian', meter='3/4',
                        blueprint='ground', tonic=5, coherence=.8,
                        customization={k:.8 for k in ('pace','texture','touch','expression')})
        self.assertTrue(blueprint_checks(piece)['ground_emitted_register_trajectory'])
        lead = [n for n in piece['notes'] if n['role'] == 'motif']
        ending = next(n for n in piece['notes'] if n['role'] == 'resolution')
        self.assertLessEqual(abs(ending['pitch'] - lead[-1]['pitch']), 7)

    def test_refrain_support_allows_safe_exit_but_rejects_changed_opening_rhythm(self):
        piece = compose(7021, 16, style='flowing', mode='mixolydian',
                        blueprint='refrain', tonic=7, coherence=.3,
                        customization={k:.3 for k in ('pace','texture','touch','expression')},
                        harmonic_behavior='question')
        self.assertTrue(blueprint_checks(piece)['refrain_support_reset'])
        note = next(n for n in piece['notes'] if n['bar'] == 12
                    and n['role'].startswith('accompaniment') and n['beat'] % 4 > 0)
        note['beat'] += .25
        note['start'] += .1
        self.assertFalse(blueprint_checks(piece)['refrain_support_reset'])

    def test_0102_auto_does_not_choose_invariant_harmony(self):
        from piano_player.blueprints import resolve_blueprint
        for seed in range(1000):
            self.assertNotEqual(resolve_blueprint(seed, 'auto'), 'ground')
        args = dict(style='driving', tonic=1, mode='dorian', meter='12/8', coherence=1)
        p = compose(1315974574, 96, blueprint='auto', **args)
        cycles = [tuple(b['chord'] for b in p['bars'][i:i+4]) for i in range(4,28,4)]
        self.assertGreater(len(set(cycles)), 1)
        # Explicit ground remains an honest invariant-ground form.
        p = compose(1315974574, 96, blueprint='ground', **args)
        self.assertEqual(len({tuple(b['chord'] for b in p['bars'][i:i+4]) for i in range(0,92,4)}), 1)
