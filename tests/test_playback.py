import unittest
import numpy as np
from piano_player.playback import join_tail

class TransitionTests(unittest.TestCase):
    def test_opening_attack_is_preserved_and_previous_tail_releases(self):
        tail=np.ones((100,2),dtype='float32')*.1
        opening=np.zeros((200,2),dtype='float32')
        opening[0]=.3
        result=join_tail(tail,opening)
        np.testing.assert_allclose(result[0],[.4,.4])
        np.testing.assert_allclose(result[99:],0)
        self.assertEqual(float(opening[0,0]),float(np.float32(.3)))

    def test_sum_clipping_is_rejected_even_when_sources_are_valid(self):
        with self.assertRaises(RuntimeError):
            join_tail(np.ones((100,2))*.6,np.ones((200,2))*.6)
