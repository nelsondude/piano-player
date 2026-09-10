"""Protect the lead from optional voices, including notes held by sustain."""
import unittest
from piano_player.composition import compose


from scripts.audit_voicing import support_clashes


class VoicingSafetyTests(unittest.TestCase):
    def test_sparse_opening_keeps_tonic_quality_and_ordered_notes(self):
        from scripts.audit_tonality import inspect
        from scripts.audit_blueprints import safety_checks
        piece=compose(310,48,style='spacious',tonic=5,mode='minor')
        self.assertTrue(inspect(piece)['checks']['opening_establishes_tonic_quality'])
        self.assertTrue(all(safety_checks(piece).values()))
        self.assertEqual(support_clashes(piece),[])

    def test_deliberate_melodic_half_steps_and_ornaments_are_preserved(self):
        from unittest.mock import patch
        with patch('piano_player.voicing.protect_melody',side_effect=lambda p:p):
            before=compose(41,48,style='flowing')
        after=compose(41,48,style='flowing')
        protected=lambda p:[n for n in p['notes'] if n['role'] in
                           ('motif','appoggiatura','resolution','suspension','suspension-resolution')]
        self.assertEqual(protected(before),protected(after))

    def test_emitted_reverie_support_does_not_linger_beside_melody(self):
        piece=compose(310,48,style='reverie',blueprint='refrain',mode='major')
        self.assertEqual(support_clashes(piece),[])

    def test_all_forms_and_characters_use_the_guard(self):
        from piano_player.styles import STYLES
        for style in STYLES:
            for form in ('developmental_arch','refrain','ground'):
                with self.subTest(style=style,form=form):
                    piece=compose(2401,48,style=style,blueprint=form)
                    self.assertEqual(support_clashes(piece),[])
