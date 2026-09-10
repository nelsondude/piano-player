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
        notes=[n for n in p['notes'] if n['role']=='motif' and n['bar']==33]
        self.assertIn((notes[-1]['pitch']-p['tonic'])%12,(7,11,2,5))

    def test_preceding_natural_seventh_releases_before_dominant_pedal_clear(self):
        p=self.piece
        boundary=p['bars'][33]['start']
        clear=max(e['time'] for e in p['pedals'] if e['value']==0 and e['time']<boundary)
        for n in p['notes']:
            if n['bar']==32 and n['role']=='motif' and (n['pitch']-p['tonic'])%12==10:
                self.assertLessEqual(n['start']+n['duration'],clear+.002)

    def test_crest_arrival_clears_preparation_without_an_added_neighbor(self):
        p=self.piece
        i=next(i for i,b in enumerate(p['bars']) if b['section']=='apex')
        self.assertFalse(any(n['role']=='appoggiatura' and n['bar']==i for n in p['notes']))
        self.assertEqual(p['bars'][i]['chord'],'i')
        arrival=next(n for n in p['notes'] if n['role']=='motif' and n['bar']==i)
        self.assertEqual(arrival['pitch']%12,p['tonic'])
        self.assertTrue(any(e['value']==0 and 0 < p['bars'][i]['start']-e['time'] < .12
                            for e in p['pedals']))
