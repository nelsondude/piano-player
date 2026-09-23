import copy
import unittest
from unittest.mock import Mock

from piano_player.composition import compose
from piano_player.desktop import DesktopEngine
from piano_player.journey import choose, palette, prepare, transition_gap
from piano_player.session import SessionPlanner
from scripts.audit_blueprints import audit_piece
from piano_player.validate import meter_checks


class JourneyTests(unittest.TestCase):
    def test_major_minor_moves_are_relatives_or_fifths_and_modal_moves_share_notes(self):
        for mode in ('minor','major','dorian','mixolydian'):
            for tonic in range(12):
                prev=dict(tonic=tonic,mode=mode)
                for seed in range(30):
                    d=choose(seed,1,prev)
                    self.assertEqual(d,choose(seed,1,prev))
                    self.assertGreaterEqual(len(palette(tonic,mode)&palette(d['tonic'],d['mode'])),6)
                    self.assertNotEqual((tonic,mode),(d['tonic'],d['mode']))
                    if mode in ('major','minor') and d['mode'] in ('major','minor'):
                        if mode==d['mode']:self.assertIn((d['tonic']-tonic)%12,(5,7))
                        else:self.assertEqual((d['tonic']-tonic)%12,3 if mode=='minor' else 9)

    def test_actual_desktop_journey_preserves_notes_safety_and_reproducibility(self):
        engine=DesktopEngine.__new__(DesktopEngine)
        engine.compose=compose
        engine.diagnose=Mock()
        modes=set()
        for meter in ('4/4','3/4','12/8'):
            previous=planner=None
            settings=('auto',.7,{'expression':'auto'},meter,'auto','smooth')
            for index in range(12):
                piece,planner,_,_=engine._piece(settings,100+index,planner,index,previous)
                duplicate=engine._piece(settings,100+index,planner,index,previous)[0]
                self.assertEqual(piece,duplicate)
                base=compose(piece['seed'],len(piece['bars']),piece['tonic'],style=piece['character'],
                             mode=piece['mode'],customization=settings[2],meter=meter,blueprint='auto',
                             harmonic_behavior=piece['harmonic_identity']['behavior'])
                self.assertEqual([(n['pitch'],n['beat'],n['role']) for n in piece['notes']],
                                 [(n['pitch'],n['beat'],n['role']) for n in base['notes']])
                self.assertTrue(all(meter_checks(piece).values()))
                a=audit_piece(piece)
                self.assertTrue(a['passed'],(index,meter,{k:v for k,v in a['checks'].items() if not v}))
                modes.add(piece['mode'])
                previous=piece
        self.assertEqual(modes,{'minor','major','dorian','mixolydian','lydian'})

    def test_handover_finishes_all_keys_and_keeps_context(self):
        a=compose(1,24,tonic=9,style='flowing',mode='minor')
        b=compose(2,24,tonic=0,style='flowing',mode='major')
        d=dict(tonic=0,mode='major',relation='relative',shared_pitch_classes=7)
        p=prepare(b,a,d,1,1)
        self.assertIn(p['journey']['gap_before_seconds'],(.55,1.25))
        self.assertEqual(p['journey']['recent'][-1],dict(tonic=0,mode='major'))
        self.assertEqual(p['tempo_map'][-1],b['tempo_map'][-1])
        self.assertTrue(all(n['start']+n['duration']<=p['duration']+.001 for n in p['notes']))
        self.assertEqual(a['notes'],compose(1,24,tonic=9,style='flowing',mode='minor')['notes'])

    def test_resuming_archived_context_reproduces_the_next_piece(self):
        e=DesktopEngine.__new__(DesktopEngine)
        e.compose=compose
        e.diagnose=Mock()
        settings=('auto',.7,{},'4/4','auto','smooth')
        previous=planner=None
        for index in range(3):
            previous,planner,_,_=e._piece(settings,2401+index,planner,index,previous)
        expected=e._piece(settings,2404,planner,3,previous)[0]
        ctx=previous['journey']
        restored=SessionPlanner(ctx['planner_seed'],style='auto',journey='smooth')
        actual=e._piece(settings,previous['seed']+1,restored,ctx['index']+1,copy.deepcopy(previous))[0]
        self.assertEqual(actual,expected)

    def test_character_path_uses_felt_pulse_across_meters(self):
        from scripts.verify_journey import chain
        paths=[[(p['tonic'],p['mode'],p['character']) for p in chain(2401,meter,5)]
               for meter in ('4/4','3/4','12/8')]
        self.assertEqual(paths[0],paths[1])
        self.assertEqual(paths[0],paths[2])

    def test_desktop_fixed_mood_survives_a_smooth_continuation(self):
        engine = DesktopEngine.__new__(DesktopEngine)
        engine.compose = compose
        engine.diagnose = Mock()
        settings = ("auto", .7, {}, "4/4", "auto", "smooth", "minor")
        first, planner, _, _ = engine._piece(settings, 2401)
        second, _, _, _ = engine._piece(settings, 2402, planner, 1, first)
        self.assertEqual((first["mode"], second["mode"]), ("minor", "minor"))
        self.assertNotEqual(first["tonic"], second["tonic"])
        self.assertEqual(second["journey"]["policy"], "smooth")

    def test_fixed_mood_journey_still_explores_home_keys(self):
        for mood in ("minor", "major", "dorian", "mixolydian"):
            engine = DesktopEngine.__new__(DesktopEngine)
            engine.compose = compose
            engine.diagnose = Mock()
            settings = ("auto", .7, {}, "4/4", "auto", "smooth", mood)
            previous = planner = None
            tonics = []
            for index in range(20):
                previous, planner, _, _ = engine._piece(
                    settings, 2401 + index, planner, index, previous)
                self.assertEqual(previous["mode"], mood)
                tonics.append(previous["tonic"])
            self.assertGreaterEqual(len(set(tonics)), 9)

    def test_exploration_remembers_pitch_collections_and_stays_compatible(self):
        from piano_player.journey import region
        self.assertEqual({region(0,'major'),region(9,'minor'),region(2,'dorian'),region(7,'mixolydian')},{0})
        visited=[]
        previous=None
        for index in range(100):
            d=choose(2401,index,previous)
            if previous:
                self.assertGreaterEqual(len(palette(previous['tonic'],previous['mode'])&palette(d['tonic'],d['mode'])),6)
            recent=[] if previous is None else previous['journey']['recent'][-3:]
            visited.append(region(d['tonic'],d['mode']))
            previous=dict(tonic=d['tonic'],mode=d['mode'],journey=dict(
                recent=recent+[dict(tonic=d['tonic'],mode=d['mode'])],regions=visited[-16:]))
        self.assertGreaterEqual(len(set(visited)),10)
        p=compose(2401,24,style='flowing',mode=d['mode'],tonic=d['tonic'])
        prepared=prepare(p,None,d,2401,0)
        self.assertEqual(prepared['journey']['regions'],[region(p['tonic'],p['mode'])])
        self.assertEqual(prepared['journey']['version'],2)
