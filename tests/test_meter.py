import unittest
from piano_player.composition import compose
from piano_player.ideas import create_theme, accompaniment_pattern
from piano_player.styles import STYLES


class MeterTests(unittest.TestCase):
    def test_melodies_and_duple_patterns_use_notated_subdivisions(self):
        for seed in range(100):
            for beat in create_theme(seed)['beats']:
                self.assertAlmostEqual(beat * 4, round(beat * 4))
        for name in ('broken', 'tolling', 'pendulum', 'eighths', 'driving'):
            for event in accompaniment_pattern(name):
                self.assertAlmostEqual(event['beat'] * 4, round(event['beat'] * 4))

    def test_regular_forms_and_clear_final_arrival(self):
        for style in STYLES:
            for seed in range(10):
                piece = compose(seed, 48, style=style)
                arc = {s['section']: s['bars'] for s in piece['story']['arc']}
                for section, length in arc.items():
                    if section not in ('development', 'apex'):
                        self.assertEqual(length % 2, 0, (style, section, length))
                self.assertEqual((arc['development'] + arc['apex']) % 4, 0)
                self.assertEqual(piece['bars'][-2]['chord'], 'V7')
                self.assertEqual(piece['bars'][-1]['chord'], 'I' if piece.get('mode') == 'major' else 'i')
                final = next(n for n in piece['notes'] if n['role'] == 'resolution')
                self.assertEqual(final['beat'] % 4, 2)

    def test_clock_audit_catches_missing_beats_and_shifted_barlines(self):
        from piano_player.validate import meter_checks
        piece = compose(1013, 48, style='driving')
        self.assertTrue(all(meter_checks(piece).values()))
        piece['bars'][3]['start'] += .2
        self.assertFalse(meter_checks(piece)['four_beats_per_bar'])
        piece['tempo_map'].pop()
        self.assertFalse(meter_checks(piece)['four_beats_per_bar'])

    def test_midi_retains_meter_tempo_and_performed_seconds(self):
        import tempfile
        from pathlib import Path
        import mido
        from piano_player.render import export_midi, messages
        piece = compose(1014, 48, style='unfolding')
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'piece.mid'
            export_midi(piece, path)
            midi = mido.MidiFile(path)
            signature = next(m for m in midi.tracks[0] if m.type == 'time_signature')
            self.assertEqual((signature.numerator, signature.denominator), (4, 4))
            elapsed = 0
            actual = []
            for message in midi:
                elapsed += message.time
                if not message.is_meta:
                    actual.append(elapsed)
            expected = [m.time for m in messages(piece)]
            self.assertEqual(len(actual), len(expected))
            self.assertLess(max(abs(a-b) for a,b in zip(actual, expected)), .002)

    def test_all_voices_obey_declared_subdivisions(self):
        from piano_player.validate import meter_checks
        for seed in range(30):
            for style in STYLES:
                self.assertTrue(all(meter_checks(compose(seed, 48, style=style)).values()))
        piece = compose(1013, 48, style='driving')
        accompaniment = next(n for n in piece['notes'] if n['role'].startswith('accompaniment'))
        accompaniment['beat'] += .07
        self.assertFalse(meter_checks(piece)['intentional_subdivisions'])

    def test_incorrect_meter_label_and_performance_clock_are_rejected(self):
        from piano_player.validate import meter_checks
        piece = compose(1013, 48, style='driving')
        piece['meter'] = {'numerator': 3, 'denominator': 4}
        self.assertFalse(meter_checks(piece)['declared_meter_matches_score'])
        piece = compose(1013, 48, style='driving')
        piece['notes'][10]['grid_time'] += .15
        self.assertFalse(meter_checks(piece)['performance_follows_score_clock'])
