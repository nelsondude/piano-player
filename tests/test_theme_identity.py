"""Actual emitted-note regressions using the independently authored audit."""
import unittest
from piano_player.composition import compose
from piano_player.styles import STYLES
from scripts.audit_theme_identity import audit_piece


class ThemeIdentityTests(unittest.TestCase):
    def test_all_four_objectives_across_characters_and_coherence(self):
        for style in STYLES:
            for coherence in (0, .7, 1):
                for bars in (16, 32, 48, 96):
                    for seed in (0, 3, 9):
                        result = audit_piece(compose(seed, bars, style=style, coherence=coherence))
                        self.assertTrue(result['passed'], (style, coherence, bars, seed, result))

    def test_checker_rejects_broken_hook_answer_and_return(self):
        for objective, section in (('1', 'question'), ('2', 'partial_answer'), ('4', 'changed_return')):
            piece = compose(3, 48, style='driving')
            notes = [n for n in piece['notes'] if n['role'] == 'motif'
                     and piece['bars'][n['bar']]['section'] == section]
            first_phrase = piece['bars'][notes[0]['bar']]['phrase']
            notes = [n for n in notes if piece['bars'][n['bar']]['phrase'] == first_phrase]
            if objective == '1':
                notes[4]['beat'] += .125
            else:
                notes[-1 if objective == '2' else 1]['pitch'] += 1
            self.assertTrue(audit_piece(piece)['failures'][objective])

    def test_octave_change_does_not_also_restore_an_accompaniment_attack(self):
        # Seed3 previously lost a Driving accompaniment attack only in the low
        # melodic octave. Planned masks passed; emitted notes failed.
        piece = compose(3, 96, style='driving')
        self.assertFalse(audit_piece(piece)['failures']['3'])
        development = [i for i, b in enumerate(piece['bars']) if b['section'] == 'development']
        removed = next(n for n in piece['notes'] if n['bar'] in development[8:12]
                       and n['role'].startswith('accompaniment'))
        piece['notes'].remove(removed)
        self.assertTrue(audit_piece(piece)['failures']['3'])

    def test_ten_seed_batch_has_distinct_scores_without_relying_on_performance_noise(self):
        for style in STYLES:
            signatures = set()
            for seed in range(1020, 1030):
                piece = compose(seed, 48, style=style)
                signatures.add(tuple((n['pitch'] - piece['tonic'], n['beat'], n['role'])
                                     for n in piece['notes']))
            self.assertEqual(len(signatures), 10, style)
