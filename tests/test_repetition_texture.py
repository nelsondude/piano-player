"""Whole-score repetition: actual changed output, preserved musical contracts."""
import copy
import unittest
from unittest.mock import patch
from piano_player.composition import compose
from piano_player.repetition_texture import vary_repeated_texture
from scripts.audit_blueprints import safety_checks, blueprint_checks


class TextureRepetitionTests(unittest.TestCase):
    def test_all_sections_assessed_and_both_hands_count(self):
        p = compose(310, 48, style='lyrical')
        covered = [i for d in p['repetition']['decisions'] for i in range(d['start'], d['start'] + d['length'])]
        self.assertEqual(covered, list(range(48)))
        sections = {d['section'] for d in p['repetition']['decisions'] if d['changed_notes']}
        self.assertTrue({'question', 'partial_answer', 'changed_return', 'release', 'retreat'} <= sections)
        from piano_player.repetition_texture import _fingerprint, _similarity
        a = [dict(beat=0, pitch=72, role='motif'), dict(beat=0, pitch=48, role='bass')]
        b = copy.deepcopy(a); b[1]['pitch'] = 53
        self.assertLess(_similarity(_fingerprint(a, 0, 4), _fingerprint(b, 0, 4)), .84)
        # Different velocity and microtiming do not excuse a structural copy.
        b = [dict(n, velocity=40, start=10.001) for n in a]
        self.assertEqual(_similarity(_fingerprint(a, 0, 4), _fingerprint(b, 0, 4)), 1)

    def test_all_styles_forms_meters_preserve_anchors_and_are_deterministic(self):
        for style in ('lyrical','flowing','spacious','driving','unfolding','reverie'):
            for form in ('developmental_arch','refrain','ground'):
                for meter in ('4/4','3/4','6/8','12/8'):
                    with self.subTest(style=style, form=form, meter=meter):
                        args=dict(style=style, blueprint=form, meter=meter, mode='lydian')
                        with patch('piano_player.repetition_texture.vary_repeated_texture', side_effect=lambda p:p):
                            before=compose(310,48,**args)
                        after=compose(310,48,**args)
                        def anchors(p):
                            return [(n['role'], n['pitch'], n['beat']) for n in p['notes']
                                    if n['role'] in ('motif','bass','resolution')]
                        self.assertEqual(anchors(before), anchors(after))
                        checks=safety_checks(after)|blueprint_checks(after)
                        self.assertTrue(all(checks.values()), checks)
                        self.assertEqual(after,compose(310,48,**args))

    def test_quiet_repeats_use_existing_voices_without_filling_rests(self):
        p=compose(310,48,style='lyrical')
        quiet=[d for d in p['repetition']['decisions'] if d['section']=='retreat' and d['changed_notes']]
        self.assertTrue(quiet)
        self.assertTrue(all(d['technique']=='voice-balance' for d in quiet))

    def test_repeated_sparse_material_is_varied_even_in_coda(self):
        sections=('question','partial_answer','opening_out','retreat','development','release','changed_return','coda')
        plan=[dict(section=section,phrase=str(i),local=j) for i,section in enumerate(sections) for j in range(2)]
        notes=[dict(role='motif',pitch=72,beat=bar*4.,bar=bar,start=bar*4.,grid_time=bar*4.,duration=1.,velocity=60)
               for bar in range(16)]
        p=dict(seed=1,meter=dict(numerator=4,denominator=4),bars=[{} for _ in range(16)],
               story=dict(plan=plan),notes=notes,tempo_map=[dict(beat=i,bpm=60) for i in range(64)])
        vary_repeated_texture(p)
        ds=p['repetition']['decisions']
        self.assertEqual(ds[0]['technique'],'retain')
        self.assertTrue(all(d['changed_notes'] for d in ds[1:]))
        self.assertEqual(ds[-1]['technique'],'voice-balance')
        self.assertEqual(len(p['notes']),16)
        self.assertEqual({n['pitch'] for n in p['notes']},{72})

    def test_support_corruption_still_fails_return_contract(self):
        p=compose(310,48,style='flowing',blueprint='refrain')
        start=next(i for i,b in enumerate(p['bars']) if b['blueprint_section']=='refrain-a3')
        for n in p['notes']:
            if start <= n['bar'] < start+2 and n['role'].startswith('accompaniment'):
                n['beat'] += .33
        self.assertFalse(blueprint_checks(p)['refrain_support_reset'])

if __name__=='__main__': unittest.main()
