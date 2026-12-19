import io
import threading
import time

import mido
import numpy as np

from piano_player import library, pianodisc
from piano_player.desktop import DesktopEngine
from piano_player.history import PieceHistory


def midi(path, events, tempo=500_000):
    source = mido.MidiFile(ticks_per_beat=480)
    track = source.add_track()
    track.append(mido.MetaMessage('set_tempo', tempo=tempo))
    track.extend(events)
    source.save(path)
    return path


def on(note, velocity, time=0):
    return mido.Message('note_on', note=note, velocity=velocity, time=time)


def pedal(value, time=0):
    return mido.Message('control_change', control=64, value=value, time=time)


def test_tempo_changes_restrikes_and_pedal_survive(tmp_path):
    piece = library.read_midi(midi(tmp_path / 'a.mid', [
        on(60, 33), pedal(90, 240), on(60, 71, 240), mido.MetaMessage('set_tempo', tempo=1_000_000),
        on(60, 0, 480)]))
    assert [(n['velocity'], n['start'], n['duration']) for n in piece['notes']] == [(33, 0, .5), (71, .5, 1)]
    assert piece['pedals'][0] == dict(time=.25, value=90)
    assert piece['pedals'][-1]['value'] == 0    # never ends with the pedal down


def test_excerpt_carries_pedal_and_written_midi_matches(tmp_path):
    piece = dict(notes=[dict(pitch=60 + i, velocity=40 + i, start=float(i), duration=.5) for i in range(6)],
                 pedals=[dict(time=1.5, value=100), dict(time=3.5, value=0)], duration=6)
    cut = library.excerpt(piece, 2, 5)
    assert [n['pitch'] for n in cut['notes']] == [62, 63, 64]
    assert cut['pedals'] == [dict(time=0, value=100), dict(time=1.5, value=0)]
    library.write_midi(cut, tmp_path / 'x.mid')
    again = library.read_midi(tmp_path / 'x.mid')
    assert [(n['pitch'], n['velocity']) for n in again['notes']] == [(n['pitch'], n['velocity']) for n in cut['notes']]
    assert all(abs(a['start'] - b['start']) < .001 for a, b in zip(again['notes'], cut['notes']))


def test_register_is_idempotent_and_flags_mechanical_files(tmp_path):
    path = midi(tmp_path / 'grid.mid', [m for i in range(12) for m in (on(60 + i, 64), on(60 + i, 0, 240))])
    entry, new = library.register(path, 'Grid', 'Nobody', root=tmp_path / 'lib')
    assert new and not library.register(path, 'Other', 'Name', root=tmp_path / 'lib')[1]
    assert len(library.load_manifest(tmp_path / 'lib')) == 1
    assert any('flat dynamics' in w for w in entry['check']['warnings'])
    assert library.find('nobody grid', library.load_manifest(tmp_path / 'lib')) == [entry]


def test_engine_plays_library_pieces_in_order_over_pianodisc(tmp_path):
    root = tmp_path / 'lib'
    for i, name in enumerate(('A', 'B')):
        library.register(midi(tmp_path / f'{name}.mid', [on(60 + i, 50 + i), pedal(127), on(60 + i, 0, 240),
                                                         pedal(0, 240)]), name, 'X', root=root)
    blocks = []

    class Sink:
        latency = 0
        def __init__(self, **kwargs): pass
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def stop(self): pass
        def abort(self): pass
        def write(self, audio): blocks.append(audio[:, 1].copy()); time.sleep(.001)

    output, commands = io.StringIO(), library._Commands()
    ids = [e['id'] for e in library.load_manifest(root)]
    engine = DesktopEngine(stdin=commands, stdout=output, library_root=root, stream_factory=Sink,
                           diagnostics_path=None, history=PieceHistory(tmp_path / 'history'),
                           device_query=lambda kind: dict(index=0, name='fake', max_output_channels=2))
    runner = threading.Thread(target=engine.run, daemon=True)
    commands.send(command='volume', value=1)
    commands.send(command='library', piece_ids=['missing'])
    commands.send(command='library', piece_ids=ids, output_mode='pianodisc')
    runner.start()
    deadline = time.time() + 10
    while time.time() < deadline and '"title":"B"' not in output.getvalue():
        time.sleep(.01)
    time.sleep(.1)
    commands.send(command='quit')
    runner.join(timeout=5)
    assert not runner.is_alive()
    assert 'not available' in output.getvalue()
    assert not (tmp_path / 'history').exists()    # library pieces stay out of generated history
    heard = [(s, d) for _, s, d in pianodisc.decode(np.concatenate(blocks))]
    assert heard[:4] == [(0xB0, (64, 127)), (0x90, (60, 50)), (0x90, (60, 0)), (0xB0, (64, 0))]
    assert (0x90, (61, 51)) in heard
    assert heard[-1] == (0xB0, (64, 0))


def test_pianodisc_pedal_is_reduced_to_changes_and_soft_notes_can_be_lifted(tmp_path):
    path = midi(tmp_path / 'p.mid', [pedal(30), pedal(70), on(60, 1), pedal(110, 10), pedal(50, 10), on(64, 127),
                                     on(60, 0, 480), on(64, 0)])
    entry, _ = library.register(path, 'P', 'X', root=tmp_path / 'lib')
    piece = library.playable(entry, root=tmp_path / 'lib', softest=25, switch_pedal=True)
    assert [p['value'] for p in piece['pedals']] == [127, 0]
    assert [n['velocity'] for n in piece['notes']] == [25, 127]
    assert len(library.playable(entry, root=tmp_path / 'lib')['pedals']) == 5


def test_song_lists_skip_comments(tmp_path):
    path = tmp_path / 'songs.txt'
    path.write_text('# mine\n\na.wav | New Home | Austin Farwell\n')
    assert list(library.read_list(path)) == [('a.wav', 'New Home', 'Austin Farwell', None)]
