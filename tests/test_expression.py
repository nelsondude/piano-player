"""Performance checks on emitted timing/notes and the exported MIDI clock."""
import tempfile
import unittest
from pathlib import Path

import mido
import numpy as np

from piano_player.composition import compose
from piano_player.render import export_midi, messages
from piano_player.validate import meter_checks
from scripts.audit_blueprints import safety_checks


def releases(piece):
    width = piece['meter']['numerator'] * 4 // piece['meter']['denominator']
    groups = {}
    for i, bar in enumerate(piece['bars']):
        groups.setdefault(bar['phrase'], []).append(i)
    # Derive the interval clock from actual note grid where possible elsewhere;
    # here recompute from exported tempo intervals, never performance labels.
    tempos = np.array([t['bpm'] for t in piece['tempo_map']])
    return np.array([1 - tempos[(ids[-1]+1)*width-1]/max(tempos[ids[0]*width:(ids[-1]+1)*width])
                     for ids in groups.values()])


class ExpressionTests(unittest.TestCase):
    def test_auto_is_seeded_per_piece_and_matches_the_resolved_manual_setting(self):
        from piano_player.expression import resolve_expression
        for style in ('flowing', 'driving', 'reverie'):
            for blueprint in ('developmental_arch', 'ground', 'refrain'):
                choices = [resolve_expression(seed, style, blueprint, 'auto') for seed in range(100)]
                self.assertEqual(set(choices), {0., .5, 1.})
                self.assertGreater(choices.count(.5), choices.count(1.))
                for amount in (0., .5, 1.):
                    seed = choices.index(amount)
                    auto = compose(seed,16,style=style,blueprint=blueprint,
                                   customization={'expression':'auto'},meter='3/4')
                    manual = compose(seed,16,style=style,blueprint=blueprint,
                                     customization={'expression':amount},meter='3/4')
                    self.assertEqual(auto['performance']['expression'],amount)
                    self.assertEqual(auto['customization']['expression'],'auto')
                    auto['customization']['expression']=amount
                    self.assertEqual(auto,manual)
        for invalid in ('random', 'bad', -1):
            with self.assertRaises(ValueError): compose(3,customization={'expression':invalid})

    def test_final_meter_retains_release_and_control_strength(self):
        for style in ('flowing', 'driving', 'reverie', 'spacious', 'lyrical', 'unfolding'):
            for blueprint in ('developmental_arch', 'ground', 'refrain'):
                for seed in (41, 2401):
                    values = []
                    for amount in (0, .5, 1):
                        scores = [compose(seed, style=style, blueprint=blueprint, meter=m,
                                          customization={'expression': amount})
                                  for m in ('4/4','3/4','12/8')]
                        ratios = [releases(p) for p in scores]
                        np.testing.assert_allclose(ratios[0], ratios[1], atol=.00001)
                        np.testing.assert_allclose(ratios[0], ratios[2], atol=.00001)
                        values.append(float(np.median(ratios[0])))
                        for p in scores:
                            self.assertTrue(all(meter_checks(p).values()))
                            checks = safety_checks(p)
                            self.assertTrue(all(checks.values()), (style, blueprint, amount, checks))
                    self.assertLess(values[0], values[1])
                    self.assertLess(values[1], values[2])

    def test_expression_preserves_notes_and_increases_emitted_velocity_contrast(self):
        for style in ('flowing','driving','reverie','spacious','lyrical','unfolding'):
            pieces = [compose(2401,style=style,customization={'expression':e}) for e in (0,.5,1)]
            signature = lambda p: [(n['pitch'],n['beat'],n['role']) for n in p['notes']]
            self.assertEqual(signature(pieces[0]), signature(pieces[1]))
            self.assertEqual(signature(pieces[1]), signature(pieces[2]))
            first = [n for n in pieces[0]['notes'] if n['role']=='motif']
            last = [n for n in pieces[2]['notes'] if n['role']=='motif']
            changes = [b['velocity']-a['velocity'] for a,b in zip(first,last)]
            self.assertGreater(max(changes), 1)
            self.assertLess(min(changes), -1)
            # Every note retains its performed displacement from the score grid.
            np.testing.assert_allclose([n['start']-n['grid_time'] for n in pieces[0]['notes']],
                                       [n['start']-n['grid_time'] for n in pieces[2]['notes']], atol=.000002)

    def test_releases_are_contextual_seeded_and_default_is_natural(self):
        p=compose(2401,style='flowing')
        self.assertEqual(p,compose(2401,style='flowing',customization={'expression':.5}))
        self.assertEqual(p,compose(2401,style='flowing'))
        phrases=p['performance']['phrases']
        ordinary=[x['release_actual_percent'] for x in phrases if not x['important']]
        important=[x['release_actual_percent'] for x in phrases if x['important']]
        self.assertGreater(np.median(important),np.median(ordinary)+5)
        self.assertGreater(np.ptp(ordinary),1)
        self.assertTrue(5 < np.median(ordinary) < 12)
        for invalid in (True, -1, 2, float('nan')):
            with self.assertRaises(ValueError): compose(2401, customization={'expression':invalid})

    def test_exported_midi_plays_the_same_expressive_seconds_and_velocities(self):
        for meter in ('4/4','3/4','12/8'):
            p=compose(2401,16,style='flowing',meter=meter,customization={'expression':1})
            with tempfile.TemporaryDirectory() as directory:
                path=Path(directory)/'expression.mid'
                export_midi(p,path)
                elapsed=0
                actual=[]
                for msg in mido.MidiFile(path):
                    elapsed+=msg.time
                    if msg.type=='note_on': actual.append((msg.note,msg.velocity,elapsed))
            expected=[(msg.note,msg.velocity,msg.time) for msg in messages(p) if msg.type=='note_on']
            self.assertEqual([x[:2] for x in expected],[x[:2] for x in actual])
            self.assertLess(max(abs(a[2]-b[2]) for a,b in zip(expected,actual)),.002)
