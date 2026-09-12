import math
import unittest
from piano_player.composition import compose
from piano_player.styles import STYLES


def phrases(piece):
    groups = {}
    for index, bar in enumerate(piece['bars']):
        groups.setdefault(bar['phrase'], []).append(index)
    return [(piece['bars'][bars[0]], [
        (int(round((n['beat'] - bars[0] * 4) * 10000)), n['pitch'])
        for n in sorted(piece['notes'], key=lambda n: n['beat'])
        if n['role'] == 'motif' and n['bar'] in bars
    ]) for bars in groups.values()]


class CoherenceTests(unittest.TestCase):
    def test_complete_pitch_and_score_rhythm_returns_across_styles_and_seeds(self):
        for style in STYLES:
            for seed in range(310, 320):
                piece = compose(seed, style=style, coherence=.7)
                realized = phrases(piece)
                opening = realized[0][1]
                returns = [notes for bar, notes in realized if bar['recall']]
                self.assertIn(opening, returns, (style, seed, returns))
                self.assertTrue(any(bar['recall'] and bar['section'] in ('development', 'release')
                                    for bar, notes in realized))

    def test_control_changes_recurrence_without_changing_theme_or_tonic(self):
        for style in STYLES:
            for seed in range(310, 320):
                pieces = [compose(seed, style=style, coherence=c) for c in (0, .7, 1)]
                counts = [sum(b['recall'] for b in p['bars']) for p in pieces]
                self.assertEqual(counts, sorted(counts))
                self.assertGreater(counts[-1], counts[0])
                self.assertEqual(len({p['tonic'] for p in pieces}), 1)
                self.assertEqual(pieces[0]['theme'], pieces[-1]['theme'])
                self.assertNotEqual(pieces[0]['notes'], pieces[-1]['notes'])
                self.assertEqual(pieces[-1], compose(seed, style=style, coherence=1))

    def test_short_ending_never_speeds_up_source_rhythm(self):
        for style in STYLES:
            for bars in (16, 24, 48, 80):
                piece = compose(311, bars=bars, style=style)
                source_span = piece['bars'][0]['phrase_span_beats']
                for bar in piece['bars']:
                    if bar['section'] != 'apex':
                        self.assertEqual(bar['phrase_span_beats'], source_span)
                self.assertEqual(piece['bars'][-1]['chord'], 'I' if piece.get('mode') == 'major' else 'i')

    def test_mid_form_identity_and_cadences_across_form_lengths(self):
        for style in STYLES:
            for bars in (16, 24, 32, 48, 64, 80, 96):
                for seed in range(10):
                    piece = compose(seed, bars, style=style)
                    realized = phrases(piece)
                    opening = realized[0][1]
                    self.assertTrue(any(notes == opening and bar['section'] in (('development', 'release', 'changed_return') if bars < 32 else ('development', 'release'))
                                        for bar, notes in realized), (style, bars, seed))
                    if bars >= 48:
                        self.assertTrue(any(notes == opening and bar['section'] == 'development'
                                            for bar, notes in realized), (style, bars, seed))
                    for bar in piece['bars']:
                        if bar['cadence'] == 'local-tonic':
                            self.assertEqual(bar['chord'], 'I' if piece.get('mode') == 'major' else 'i')
                    returning = [b for b in piece['bars'] if b['section'] == 'changed_return']
                    self.assertEqual(returning[-1]['chord'], 'I' if piece.get('mode') == 'major' else 'i')

    def test_rejects_invalid_values(self):
        for value in (-.1, 1.1, math.nan, math.inf, 'high', None, True, False):
            with self.assertRaises(ValueError):
                compose(1, coherence=value)
