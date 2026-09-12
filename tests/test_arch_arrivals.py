"""Realized arch regressions including downstream texture and meter policies."""
import unittest
from piano_player.composition import compose

class ArchArrivalTests(unittest.TestCase):
    def pieces(self):
        for style in ('reverie','spacious','lyrical','flowing','driving','unfolding'):
            for meter in ('4/4','3/4','12/8'):
                for texture in (0,.5,1):
                    yield compose(1562092948,48,style=style,mode='mixolydian',meter=meter,
                                  coherence=1,customization={'texture':texture})

    def test_retreat_retains_a_quiet_foreground(self):
        for p in self.pieces():
            bars={i for i,b in enumerate(p['bars']) if b['section']=='retreat'}
            lead=[n for n in p['notes'] if n['bar'] in bars and n['role']=='motif']
            self.assertTrue(lead,(p['character'],p['meter']))
            self.assertLessEqual(len(lead),2*len(bars))
            self.assertLess(max(n['velocity'] for n in lead),80)

    def test_crest_keeps_motion_without_an_added_ornament(self):
        for p in self.pieces():
            window=p['story']['intensity']
            ns=[n for n in p['notes'] if window['first_bar']<=n['bar']<=window['last_bar']]
            self.assertGreater(len([n for n in ns if n['role']=='motif']),2)
            self.assertFalse(any(n['role']=='appoggiatura' for n in ns))
            self.assertNotIn('apex',{b['section'] for b in p['bars']})
