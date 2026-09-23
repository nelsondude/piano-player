"""Regression for feedback PP-dbdd55a63b4ea6627c17a8e6."""
import unittest
from piano_player.composition import compose
from piano_player.harmonic_behavior import BEHAVIORS
from scripts.audit_blueprints import safety_checks

class TonalPresentationTests(unittest.TestCase):
    def test_minor_slow_statements_keep_tonic_and_minor_contrast(self):
        for behavior in BEHAVIORS:
            p=compose(1872011973,96,tonic=4,style='driving',mode='minor',meter='12/8',
                blueprint='refrain',coherence=1,harmonic_behavior=behavior,
                customization={'right_hand':'arpeggios','pace':1,'texture':1,'touch':1,'expression':1})
            statements=[b for b in p['bars'] if b['harmonic_role']=='departure']
            self.assertTrue(statements)
            self.assertEqual({b['chord'] for b in statements},{'i','iv'},behavior)
            self.assertTrue(any(b['chord'] in ('VI','III') for b in p['bars']))
            self.assertTrue(all(safety_checks(p).values()))

    def test_minor_arps_preserve_all_chord_tones_on_recalled_harmony(self):
        p=compose(1872011973,96,tonic=4,style='driving',mode='minor',meter='12/8',
                  blueprint='refrain',coherence=1,customization={'right_hand':'arpeggios','arpeggio_shape':'wave'})
        for i,b in enumerate(p['bars']):
            if b['recall'] and b['chord']=='iv':
                pcs={n['pitch']%12 for n in p['notes'] if n['bar']==i and n['role']=='motif'}
                self.assertTrue(set(b['harmonic_pitch_classes'][:3])<=pcs)
