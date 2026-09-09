"""Blueprint evidence is deliberately checked on emitted scores, not labels alone."""
import copy
import hashlib
import json
import unittest
from unittest.mock import patch

from piano_player.composition import compose
from piano_player.styles import STYLES
from scripts.audit_blueprints import audit_piece, blueprint_checks, safety_checks


def legacy_payload(piece):
    result = copy.deepcopy(piece)
    result.pop('blueprint', None)
    result['story'].pop('blueprint', None)
    result['story'].pop('blueprint_spec', None)
    for bar in result['bars'] + result['story']['plan']:
        bar.pop('blueprint_section', None)
        bar.pop('recurrence_class', None)
    return result


class BlueprintTests(unittest.TestCase):
    def test_default_fingerprints_after_expression_migration(self):
        # Frozen sorted-key compact JSON after the intentional Expression default
        # migration. Note identity and meter safety are checked independently.
        fixtures = [
            ('flowing', '4/4', 42, 48, '62ed1b1d2d713fa590713e4b9bb59ad5f8d950698efe18c52f75fe7fd05e5778'),
            ('reverie', '3/4', 0, 16, 'bd240e4dd11984471d14dfbc2da83a0f0a810a3fa141486724486cbc1e2dd3df'),
            ('driving', '12/8', 2102, 96, '8e12598352bc206d4c795056840c2d459b45a5c4df3b544f5b974829c024ff40'),
        ]
        for style, meter, seed, bars, expected in fixtures:
            piece = compose(seed, bars, style=style, meter=meter)
            payload = legacy_payload(piece)
            if meter != '4/4':
                for note in payload['notes']:
                    note.pop('duration')
            data = json.dumps(payload, sort_keys=True, separators=(',', ':')).encode()
            self.assertEqual(hashlib.sha256(data).hexdigest(), expected)
            self.assertEqual(piece, compose(seed, bars, style=style, meter=meter, blueprint='developmental_arch'))

    def test_repeatable_selection_and_metadata(self):
        selected = set()
        for seed in range(20):
            piece = compose(seed, 16, blueprint='auto')
            self.assertEqual(json.dumps(piece, sort_keys=True), json.dumps(compose(seed, 16, blueprint='auto'), sort_keys=True))
            selected.add(piece['blueprint'])
            self.assertEqual(piece['blueprint'], piece['story']['blueprint'])
            json.dumps(audit_piece(piece))
            self.assertTrue(all('blueprint_section' in b for b in piece['bars']))
        self.assertEqual(selected, {'developmental_arch', 'refrain', 'ground'})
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
            if legacy['bars'][note['bar']]['section'] == 'apex':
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
