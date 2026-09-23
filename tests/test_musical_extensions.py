"""Vertical musical checks: final scores, not only planner metadata."""
import unittest
from piano_player.composition import compose
from piano_player.meter import resolve_meter
from piano_player.patterns import pattern_events
from piano_player.repetition import choose_variant
from piano_player.tonality import SCALES
from scripts.audit_blueprints import safety_checks
from scripts.audit_tonality import inspect


class MusicalExtensionsTests(unittest.TestCase):
    def test_lydian_and_compound_duple_across_forms(self):
        for blueprint in ('developmental_arch','refrain','ground'):
            for style in ('flowing','spacious','driving','lyrical','unfolding','reverie'):
                p=compose(310,48,tonic=0,mode='lydian',meter='6/8',style=style,blueprint=blueprint)
                self.assertEqual(p['meter'],dict(numerator=6,denominator=8))
                checks=safety_checks(p)|inspect(p)['checks']
                self.assertTrue(all(checks.values()),(style,blueprint,checks))
                self.assertEqual(len(p['tempo_map']),144)
                self.assertTrue(any(n['pitch']%12==6 for n in p['notes']))
        self.assertIn('6/8',{resolve_meter('auto',i) for i in range(100)})
        events=pattern_events('ostinato-arch','6/8')
        self.assertGreater(events[3]['accent'],events[2]['accent'])
        self.assertGreater(events[0]['accent'],events[3]['accent'])

    def test_short_lydian_development_keeps_open_handoff(self):
        from scripts.audit_blueprints import blueprint_checks
        for style in ('lyrical','flowing','driving','reverie'):
            p=compose(41,16,style=style,mode='lydian')
            self.assertTrue(blueprint_checks(p)['arch_open_handoff'])

    def test_short_refrain_resets_ostinato_phase(self):
        from scripts.audit_blueprints import blueprint_checks
        for style,meter in (('driving','3/4'),('unfolding','4/4')):
            p=compose(41,16,style=style,mode='lydian',blueprint='refrain',meter=meter)
            self.assertTrue(all(blueprint_checks(p).values()))

    def test_ostinato_preserves_two_and_four_bar_contours(self):
        for name,period in (('ostinato-arch',2),('ostinato-journey',4)):
            for meter in ('4/4','3/4','6/8','12/8'):
                cycles=[pattern_events(name,meter,phase=i) for i in range(period*2)]
                self.assertEqual(cycles[:period],cycles[period:])
                self.assertNotEqual(cycles[0],cycles[1])
                self.assertTrue(all(e['beat']%0.5==0 for c in cycles for e in c))
        p=compose(3,48,style='flowing')
        self.assertTrue(all(safety_checks(p).values()))

    def test_countermelody_is_a_line_and_yields_to_lead(self):
        p=compose(310,48,style='spacious',mode='lydian',meter='6/8')
        counter=[n for n in p['notes'] if n['role']=='counter-melody']
        self.assertGreaterEqual(len(counter),3)
        self.assertGreater(len({n['pitch'] for n in counter}),1)
        self.assertTrue(all(n['source_bar']==n['bar']-1 for n in counter))
        self.assertTrue(all(n['beat']%3!=0 for n in counter))
        self.assertTrue(all(safety_checks(p).values()))
        self.assertEqual(p,compose(310,48,style='spacious',mode='lydian',meter='6/8'))

    def test_context_allows_restatement_development_and_transformation(self):
        values={choose_variant(seed,'development',2,'extension',.7) for seed in range(100)}
        self.assertEqual(values,set(range(6)))
        self.assertTrue(all(choose_variant(s,'development',2,'prepare',.7)<4 for s in range(100)))
        from piano_player.ideas import create_theme, phrase_variant
        theme=create_theme(41)
        base=phrase_variant(theme,0)
        for variant in (4,5):
            developed=phrase_variant(theme,variant)
            self.assertEqual(base[:theme['hook_length']],developed[:theme['hook_length']])
            self.assertEqual(base[-1],developed[-1])
            self.assertNotEqual(base,developed)

    def test_expression_increases_directional_push_and_preserves_cadence(self):
        differences=[]
        for amount in (0,.5,1):
            p=compose(310,48,style='flowing',customization={'expression':amount})
            bpm=[entry['bpm'] for entry in p['tempo_map']]
            differences.append(sum(sum(bpm[i:i+2])-sum(bpm[i+2:i+4])
                                   for i in range(0,len(bpm),4))/48)
            self.assertTrue(all(phrase['release_actual_percent']>0
                                for phrase in p['performance']['phrases']))
        self.assertLess(differences[0],differences[1])
        self.assertLess(differences[1],differences[2])

    def test_six_eight_export_retains_performed_seconds(self):
        import tempfile
        from pathlib import Path
        import mido
        from piano_player.render import export_midi, messages
        p=compose(310,16,style='flowing',mode='lydian',meter='6/8')
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'compound-duple.mid'
            export_midi(p,path)
            elapsed=0;actual=[];signature=None
            for message in mido.MidiFile(path):
                elapsed+=message.time
                if message.type=='time_signature':signature=(message.numerator,message.denominator,message.clocks_per_click)
                if message.type=='note_on':actual.append((message.note,message.velocity,elapsed))
        expected=[(m.note,m.velocity,m.time) for m in messages(p) if m.type=='note_on']
        self.assertEqual(signature,(6,8,36))
        self.assertEqual([n[:2] for n in actual],[n[:2] for n in expected])
        self.assertLess(max(abs(a[2]-b[2]) for a,b in zip(actual,expected)),.002)
