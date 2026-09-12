"""Sounded harmony regressions from the user's 0:32 / 0:37 listening notes."""
import unittest
from piano_player.composition import compose

class HarmonicContextTests(unittest.TestCase):
    def setUp(self):
        self.piece = compose(41,48,style='flowing',blueprint='developmental_arch')

    def test_minor_dominant_uses_one_form_of_the_seventh(self):
        p=self.piece
        clashes=[n for n in p['notes'] if n['role']=='motif'
                 and p['bars'][n['bar']]['chord'] in ('V','V7')
                 and (n['pitch']-p['tonic'])%12==10]
        self.assertEqual(clashes,[])

    def test_held_dominant_phrase_ending_is_supported(self):
        p=self.piece
        bar=next(i for i,b in enumerate(p['bars']) if b['section']=='release')-1
        self.assertEqual(p['bars'][bar]['chord'],'V7')
        notes=[n for n in p['notes'] if n['role']=='motif' and n['bar']==bar]
        self.assertIn((notes[-1]['pitch']-p['tonic'])%12,(7,11,2,5))

    def test_preceding_natural_seventh_releases_before_dominant_pedal_clear(self):
        p=self.piece
        boundary=p['bars'][33]['start']
        clear=max(e['time'] for e in p['pedals'] if e['value']==0 and e['time']<boundary)
        for n in p['notes']:
            if n['bar']==32 and n['role']=='motif' and (n['pitch']-p['tonic'])%12==10:
                self.assertLessEqual(n['start']+n['duration'],clear+.002)

    def test_crest_preserves_harmonic_motion_until_the_real_ending(self):
        p=self.piece
        i=next(i for i,b in enumerate(p['bars']) if b['section']=='release')
        self.assertEqual(p['bars'][i-1]['chord'],'V7')
        self.assertNotIn('apex',{b['section'] for b in p['bars']})
        lead=[n for n in p['notes'] if n['role']=='motif' and i-2<=n['bar']<i+2]
        self.assertGreater(len(lead),4)
        self.assertEqual(p['bars'][-1]['chord'],'i')
