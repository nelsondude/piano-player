import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'transcribe'))
from known import same      # noqa: E402
from youtube import songs   # noqa: E402

VIDEO = dict(id='abc', title='Two songs', channel='Someone')


def test_each_chapter_is_a_song():
    chapters = [dict(start_time=0, end_time=143.0, title='Una Mattina - Ludovico Einaudi'),
                dict(start_time=143.0, end_time=315, title='Passacaglia')]
    first, second = songs(dict(VIDEO, chapters=chapters))
    assert (first['id'], first['video'], first['title'], first['composer']) == ('abc_0-143', 'abc', 'Una Mattina', 'Ludovico Einaudi')
    assert (second['start'], second['end'], second['composer']) == (143, 315, 'Someone')


def test_a_video_without_chapters_is_one_song():
    song, = songs(dict(VIDEO, chapters=None))
    assert song['id'] == 'abc' and 'start' not in song


def test_playlist_entries_skip_removed_videos():
    entries = [dict(id='x', title='A - B', duration=100), dict(id='y', title='[Private video]', duration=None)]
    assert [s['id'] for s in songs(dict(_type='playlist', entries=entries))] == ['x']


def test_same_title_ignores_accents_and_extra_words():
    assert same("Comptine d'un autre été (Amélie)", "Comptine d'un Autre été: L'Après-Midi")
    assert not same('Experience', 'Una Mattina')
