import tempfile
import unittest
from pathlib import Path
import mido
from piano_player.composition import compose
from piano_player.render import export_midi, messages
from piano_player.styles import STYLES
from piano_player.validate import meter_checks


class OtherMetersTests(unittest.TestCase):
    def test_score_clock_form_and_pedal_across_styles(self):
        for meter, width in [('3/4', 3), ('12/8', 6)]:
            for style in STYLES:
                for bars in (16, 32, 48):
                    for seed in range(10):
                        piece = compose(seed, bars, style=style, meter=meter)
                        self.assertTrue(all(meter_checks(piece).values()), (meter, style, seed))
                        self.assertEqual(len(piece['tempo_map']), bars * width)
                        self.assertEqual(piece['bars'][-1]['chord'], 'I' if piece.get('mode') == 'major' else 'i')
                        self.assertEqual(piece['pedals'][-1]['value'], 0)
                        self.assertTrue(all(n['duration'] > 0 for n in piece['notes']))
                        self.assertTrue(all(0 <= p['time'] <= piece['duration'] for p in piece['pedals']))
                        active = {}
                        for n in piece['notes']:
                            self.assertLessEqual(active.get(n['pitch'], 0), n['start'] + .000002)
                            active[n['pitch']] = n['start'] + n['duration']

    def test_export_signature_and_performance_roundtrip(self):
        for meter in ('3/4', '12/8'):
            piece = compose(1022, 32, style='driving', meter=meter)
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / 'piece.mid'
                export_midi(piece, path)
                midi = mido.MidiFile(path)
                signature = next(m for m in midi.tracks[0] if m.type == 'time_signature')
                self.assertEqual((signature.numerator, signature.denominator), tuple(map(int, meter.split('/'))))
                elapsed, actual = 0, []
                for message in midi:
                    elapsed += message.time
                    if not message.is_meta:
                        actual.append(elapsed)
                expected = [m.time for m in messages(piece)]
                self.assertEqual(len(actual), len(expected))
                self.assertLess(max(abs(a-b) for a,b in zip(actual, expected)), .002)

    def test_default_is_unchanged_and_bad_meter_rejected(self):
        self.assertEqual(compose(42), compose(42, meter='4/4'))
        for meter in ('5/4', None, 3, []):
            with self.assertRaises(ValueError):
                compose(42, meter=meter)

    def test_wrong_barline_and_compound_subdivision_fail(self):
        piece = compose(42, meter='12/8')
        piece['notes'][4]['beat'] += .25
        self.assertFalse(meter_checks(piece)['intentional_subdivisions'])
        piece = compose(42, meter='3/4')
        piece['bars'][2]['end'] += .1
        self.assertFalse(meter_checks(piece)['declared_beats_per_bar'])
