"""Emitted-note checks for familiar and developing long passages."""
import unittest
from piano_player.composition import compose
from piano_player.styles import STYLES
from scripts.audit_coordinated_variation import audit_piece


class EpisodeDevelopmentTests(unittest.TestCase):
    def test_refrain_episode_retains_familiar_melody_over_changed_bass(self):
        piece = compose(1604241442, 72, tonic=4, style='driving', blueprint='refrain',
                        meter='3/4', mode='dorian', coherence=1,
                        customization={'expression': 1, 'pace': .5158227848101266,
                                       'texture': 1, 'touch': .9229738280747473})
        result = audit_piece(piece)
        # These are comparisons of final emitted motif and bass notes. A
        # changed backing can still support a recognizable line, while a pure
        # copied loop should not be the only behavior.
        self.assertGreater(result['changing_bass_pairs'], 0)
        self.assertGreater(result['familiar_melody_on_bass_change'], 0)
        self.assertGreater(sum(pair['relative_pitch_changes'] > 0 for pair in result['pairs']), 0)

        stagnant = [pair for pair in result['pairs']
                    if pair['relative_pitch_changes'] == 0 and pair['same_bass_cycle']]
        self.assertLess(len(stagnant), len(result['pairs']))

    def test_extended_passages_vary_across_characters_meters_and_coherence(self):
        for style in STYLES:
            for form in ('developmental_arch', 'refrain', 'ground'):
                for meter in ('4/4','3/4','12/8'):
                    for coherence in (0,1):
                        with self.subTest(style=style,form=form,meter=meter,coherence=coherence):
                            piece = compose(310, 96, style=style, blueprint=form,
                                            meter=meter, coherence=coherence)
                            result = audit_piece(piece)
                            pairs = result['pairs']
                            self.assertGreaterEqual(len(result['units']), 2)
                            # At least one actual line must change in the
                            # long body, even when another adjacent statement
                            # is intentionally exact.
                            self.assertTrue(any(pair['relative_pitch_changes'] > 0
                                                or pair['rhythm_similarity'] < 1
                                                for pair in pairs))
                            self.assertLess(
                                sum(pair['relative_pitch_changes'] == 0 and pair['same_bass_cycle']
                                    for pair in pairs), len(pairs))
                            if form != 'ground':
                                self.assertGreater(result['changing_bass_pairs'], 0)
                                self.assertGreater(result['familiar_melody_on_bass_change'], 0)
