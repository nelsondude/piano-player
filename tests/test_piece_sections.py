import unittest

from piano_player.composition import compose
from piano_player.desktop import piece_sections


class PieceSectionTests(unittest.TestCase):
    def test_exact_clock_and_complete_coverage_for_all_forms(self):
        for form in ('developmental_arch', 'refrain', 'ground'):
            for meter in ('4/4', '3/4', '12/8'):
                piece = compose(310, 49, blueprint=form, meter=meter)
                spans = piece_sections(piece)
                self.assertEqual(spans[0]['first_bar'], 1)
                self.assertEqual(spans[-1]['last_bar'], 49)
                for span in spans:
                    self.assertEqual(span['start'], piece['bars'][span['first_bar']-1]['start'])
                    self.assertEqual(span['end'], piece['bars'][span['last_bar']-1]['end'])
                for a, b in zip(spans, spans[1:]):
                    self.assertEqual(a['last_bar'] + 1, b['first_bar'])
                    self.assertEqual(a['end'], b['start'])
                if form == 'refrain':
                    self.assertEqual([s['key'] for s in spans],
                                     ['refrain-a1', 'episode-b', 'refrain-a2', 'episode-c', 'refrain-a3', 'coda'])
                if form == 'ground':
                    self.assertGreater(len(spans), 3)
                    self.assertTrue(all(s['last_bar']-s['first_bar'] == 3 for s in spans[:-1]))

    def test_empty_and_legacy_scores(self):
        self.assertEqual(piece_sections({}), [])
        self.assertEqual(piece_sections({'bars': [dict(section='question', start=0., end=2.)]}),
                         [dict(key='question', role='question', details=[], start=0., end=2., first_bar=1, last_bar=1)])

    def test_details_use_realized_operation_and_distinguish_development(self):
        piece = compose(310, 80, blueprint='ground')
        spans = piece_sections(piece)
        self.assertEqual(spans[0]['role'], 'question')
        self.assertEqual(spans[2]['role'], 'development')
        self.assertIn('Motif: continuation', spans[2]['details'])
        self.assertIn('Development: melody', spans[2]['details'])
        variant = piece['bars'][spans[2]['first_bar']-1]['melody_variant']
        self.assertIn(f'Phrase variant: {variant}', spans[2]['details'])
        self.assertIn('Register offset: +7 semitones', spans[6]['details'])
