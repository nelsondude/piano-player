import json
import sys
import tempfile
import time
import unittest

import piano_player.aria as aria
from piano_player.history import PieceHistory
from tests.test_desktop import DesktopEngineTests


def reply(times, length=400):
    return dict(notes=[[t, 60 + i % 12, 60, length] for i, t in enumerate(times)], pedals=[[0, 1], [900, 0]], took=1)


class PerformanceTests(unittest.TestCase):
    def test_a_long_silence_late_in_the_piece_is_its_end(self):
        piece = aria.performance(reply([*range(0, 60000, 500), *range(70000, 90000, 500)]))
        self.assertAlmostEqual(piece['notes'][-1]['start'], 59.5)

    def test_a_restruck_key_is_released_first(self):
        value = reply(range(0, 60000, 500))
        value['notes'] = [[t, 60, 60, 2000] for t in range(0, 60000, 500)]
        notes = aria.performance(value)['notes']
        self.assertTrue(all(a['start'] + a['duration'] < b['start'] for a, b in zip(notes, notes[1:])))

    def test_only_keys_on_a_piano_are_played(self):
        value = reply(range(0, 60000, 500))
        value['notes'] += [[100, 20, 60, 400], [200, 109, 60, 400]]
        self.assertEqual(len(aria.performance(value)['notes']), 120)


class GeneratorTests(unittest.TestCase):
    def test_one_connection_serves_requests_and_reports_errors(self):
        script = ("import sys,json\nn=0\nfor line in sys.stdin:\n n+=1\n r=json.loads(line)\n"
                  " print(json.dumps({'error':'no'} if r.get('bad') else {'n':n}),flush=True)")
        generator = aria.Generator([sys.executable, '-c', script])
        self.addCleanup(generator.close)
        self.assertEqual([generator.ask()['n'], generator.ask()['n']], [1, 2])
        with self.assertRaisesRegex(RuntimeError, 'no'):
            generator.ask(bad=True)

    def test_an_unreachable_mac_is_explained(self):
        with self.assertRaisesRegex(RuntimeError, 'could not be reached'):
            aria.Generator([sys.executable, '-c', '']).ask()


class EngineTests(DesktopEngineTests):
    """Aria through the desktop engine, with a stand-in for the model."""

    def setUp(self):
        super().setUp()
        self.made = []

        def compose(genre, seed=None, *, generator, root):
            self.made.append(genre)
            if genre == 'gospel':
                raise RuntimeError('Aria could not be reached')
            time.sleep(.05)
            return dict(seed=len(self.made), tonic=0, character='Aria', duration=.25, blueprint='aria', took=1,
                        after='x', genre=genre, title=f'After {len(self.made)}', composer='Someone',
                        notes=[dict(pitch=60, velocity=65, start=0, duration=.2)], pedals=[])
        self.original, aria.compose = aria.compose, compose
        self.addCleanup(lambda: setattr(aria, 'compose', self.original))

    def playing(self, count):
        until = time.time() + 5
        while time.time() < until:
            events = [json.loads(l[13:]) for l in self.output.getvalue().splitlines() if l.startswith('PLAYER_EVENT ')]
            found = [e for e in events if e['state'] == 'playing' and 'title' in e]
            if len(found) >= count:
                return found
            time.sleep(.01)
        self.fail(self.output.getvalue())

    def test_plays_on_and_can_be_replayed(self):
        self.input.send(dict(command='aria', genre='jazz'))
        found = self.playing(3)
        self.assertEqual([e['title'] for e in found[:3]], ['After 1', 'After 2', 'After 3'])
        self.input.send(dict(command='replay', piece_id=found[0]['piece_id']))
        self.assertIn('After 1', [e['title'] for e in self.playing(5)[3:]])

    def test_next_uses_the_piece_already_on_its_way(self):
        self.input.send(dict(command='aria', genre='jazz'))
        self.playing(1)
        self.input.send(dict(command='aria', genre='jazz'))
        self.assertEqual(self.playing(2)[1]['title'], 'After 2')

    def test_failure_is_shown(self):
        self.input.send(dict(command='aria', genre='gospel'))
        until = time.time() + 5
        while 'could not be reached' not in self.output.getvalue() and time.time() < until:
            time.sleep(.01)
        self.assertIn('could not be reached', self.output.getvalue())


del DesktopEngineTests     # its own tests run in test_desktop


class HistoryTests(unittest.TestCase):
    def test_only_the_recent_pieces_and_the_liked_ones_are_kept(self):
        with tempfile.TemporaryDirectory() as folder:
            history = PieceHistory(folder, recent_limit=3)
            ids = [history.remember(dict(seed=i), ('aria', 'jazz'))['id'] for i in range(2)]
            history.set_feedback(ids[0], 'good')
            ids += [history.remember(dict(seed=i), ('aria', 'jazz'))['id'] for i in range(2, 9)]
            self.assertEqual(history.load(ids[0])[1], ('aria', 'jazz'))
            self.assertEqual(len(list(history.root.glob('?' * 24 + '.json'))), 4)


if __name__ == '__main__':
    unittest.main()
