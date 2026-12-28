import json

from piano_player import library
from scripts import superhuman
from scripts.superhuman.score import BASS, LIMITS, MELODY, REPEAT, Score


def test_two_voices_wanting_one_key_leave_the_action_time_to_reset():
    s = Score(1, loose=0)
    s.add(1.0, 60, 40, 1, BASS)
    s.add(1.05, 60, 80, 1, MELODY)          # the tune keeps the key
    s.add(1.3, 60, 60, 1, BASS)             # far enough away to be struck again
    notes = s.finish()['notes']
    assert [n['start'] for n in notes] == [1.05, 1.3]
    assert notes[0]['velocity'] > 70
    assert notes[0]['start'] + notes[0]['duration'] < notes[1]['start']
    assert REPEAT * 1000 > LIMITS['repeat_ms']


def test_every_piece_stays_within_limits_and_installs_once(tmp_path, monkeypatch):
    # Clair de Lune starts from a recording that only the owner's library has.
    pieces = [p for p in superhuman.PIECES if not p[0].startswith('Clair')]
    monkeypatch.setattr(superhuman, 'PIECES', pieces)
    (tmp_path / 'curated.json').write_text('{"Goosebumps": {"about": "", "songs": {}}}')
    superhuman.install(tmp_path)            # stops if a piece goes over a limit
    first = (tmp_path / 'manifest.json').read_text()
    superhuman.install(tmp_path)
    assert (tmp_path / 'manifest.json').read_text() == first
    entries = library.load_manifest(tmp_path)
    assert len(entries) == len(pieces) + len(superhuman.RHYTHMS) and len(pieces) >= 20
    curated = json.loads((tmp_path / 'curated.json').read_text())
    assert list(curated) == ['Goosebumps', 'Superhuman']
    assert len(curated['Superhuman']['songs']) == len(pieces)


def test_one_key_at_a_time_means_it():
    notes = superhuman.inventions.one_at_a_time()['notes']
    assert all(a['start'] + a['duration'] <= b['start'] for a, b in zip(notes, notes[1:]))
