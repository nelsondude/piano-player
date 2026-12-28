"""Piano pieces that no pair of hands could play, for the library's Superhuman playlist.

    uv run --no-sync python -m scripts.superhuman FOLDER       # write the MIDI files and print their demands
    uv run --no-sync python -m scripts.superhuman --install    # put them in the library, replacing earlier versions

The pieces are composed here, by code, with fixed seeds. `Score.finish` and `LIMITS` keep every one playable, so they
ask for more notes than a pianist has fingers but not for more than a player piano's action can do.
"""
import hashlib
import json
from pathlib import Path
import tempfile

import numpy as np

from piano_player import library
from piano_player.pianodisc import NOTE_ON, UNIT_SECONDS, byte_units, message_bytes
from piano_player.render import messages

from . import classics, grooves, inventions, rhythms
from .score import LIMITS

PLAYLIST = 'Superhuman'
ABOUT = 'No pair of hands could play these'
COMPOSER = 'Piano Player'

# In playlist order: title, how it is written, what the listener is told, and whose music it starts from.
PIECES = [
    ('Slow Light for Six Hands', inventions.slow_light, 'A ballad. The tune, a second tune answering it, chords, bass and falling glints, all at once.'),
    ('Clair de Lune with Echoes', classics.clair, 'A real pianist’s performance, with the tune coming back from higher up the keys.', 'Claude Debussy'),
    ('Orchestra of Hammers', inventions.orchestra, 'A film score on one piano: basses, horns, harps, and the melody in three octaves.'),
    ('Blues for a Quartet of One', grooves.quartet, 'A walking bass, a pianist and two soloists trading lines. In the fourth chorus they both talk at once.'),
    ('Waterfalls in Both Directions', inventions.waterfalls, 'Arpeggios fall and climb through each other across all 88 keys.'),
    ('Canon in Five Voices', classics.pachelbel, 'Pachelbel’s idea, played strictly: five voices, one tune, each a round behind the last.', 'Johann Pachelbel'),
    ('Nightclub for 88 Keys', grooves.nightclub, 'House music. The kick drum is the lowest key, the hi-hat is the highest. Wait for the drop.'),
    ('Gymnopédie with Falling Stars', classics.satie, 'Satie’s slow waltz. After a while, a star falls onto every note of the tune.', 'Erik Satie'),
    ('Staircase Without End', inventions.staircase, 'It climbs for a minute and a half and never gets any higher. Your ears are being tricked.'),
    ('Bossa for Five Players', grooves.bossa, 'Bass, guitar, singer, flute and brushes, all very relaxed about it.'),
    ('Three, Five, Seven, Eleven', inventions.primes, 'Four rhythms in the same bar: 3, 5, 7 and 11 notes. They only meet on the first beat.'),
    ('Adagio for Hammers', inventions.bowed, 'A piano note can only fade. These grow, because each is struck again before you notice.'),
    ('Prelude at Four Speeds', classics.bach, 'Bach’s first prelude at normal, half, double and triple speed, always in step.', 'Johann Sebastian Bach'),
    ('Eight-Handed Boogie', grooves.boogie, 'Two left hands, a riff, some brass and a soloist in a hurry.'),
    ('Murmuration', inventions.murmuration, 'Eight streams of notes flying together like starlings.'),
    ('Meeting Point', inventions.meeting_point, 'One voice speeds up while the other slows down. They meet once, halfway, at 0:56.'),
    ('One Key at a Time', inventions.one_at_a_time, 'It sounds like four players, but no two keys are ever down together.'),
    ('Carillon', inventions.carillon, 'Eight church bells rung in changing order, at three speeds at once.'),
    ('Montuno Machine', grooves.montuno, 'Salsa: clave, bass, horns and a piano part in three octaves.'),
    ('Drift', inventions.drift, 'Three pianists play one pattern at almost the same speed, and slowly come apart.'),
    ('Faster Forever', inventions.faster_forever, 'It speeds up without a break for two minutes and is never any faster.'),
    ('Every String', inventions.every_string, 'One deep note at a time, and the overtones hidden inside it.'),
]

# Installed too, but listed in the Polyrhythms playlist (curated.json) among recordings rather than here.
RHYTHMS = [
    ('Rhythmicon', rhythms.rhythmicon, 'After Henry Cowell: each overtone of the chord plays that many beats a cycle. Harmony and rhythm are one thing.'),
    ('Kotekan', rhythms.kotekan, 'Two Balinese gamelan parts, each playing every other note of one line too fast for either alone.'),
    ('Bembé', rhythms.bembe, 'Afro-Cuban 12/8: a bell, a bass in four, chords in three and a tune on top.'),
    ('Two Against Three', rhythms.two_against_three, 'A slow waltz whose tune counts in twos, so the bar lines drift in and out of focus.'),
    ('Nocturne in Four Against Six', rhythms.nocturne, 'Six notes a beat below, four and then five above: the Fantaisie-Impromptu’s trick, slowed down.'),
    ('Tihai in Seven', rhythms.tihai, 'A groove in 2+2+3. Each section ends with a phrase played three times that lands exactly on the one.'),
]


# --- Checking and installing -----------------------------------------------------------

def demands(piece):
    """What a piece asks of the action and of the PianoDisc signal, which carries one byte at a time."""
    starts = np.array([n['start'] for n in piece['notes']])
    changes = sorted([(n['start'], 1) for n in piece['notes']] + [(n['start'] + n['duration'], -1) for n in piece['notes']])
    last, repeat = {}, 9.0
    for n in piece['notes']:
        repeat = min(repeat, n['start'] - last.get(n['pitch'], -9))
        last[n['pitch']] = n['start']
    free, running, late = 0.0, None, 0.0
    for message in messages(piece):
        status, data = message_bytes(message)
        if message.time > free:
            free, running = message.time, None
        free += sum(sum(byte_units(b)) for b in ([] if status == running else [status]) + list(data)) * UNIT_SECONDS
        running = status
        if status == NOTE_ON and data[1]:
            late = max(late, free - message.time)
    return dict(onsets_per_second=int(max(np.searchsorted(starts, starts + 1) - np.arange(len(starts)))),
                keys_held=int(max(np.cumsum([c for _, c in changes]))), late_ms=round(late * 1000),
                repeat_ms=int(repeat * 1000 + .5), loudest=max(n['velocity'] for n in piece['notes']))


def problems(found):
    return [f'{name} is {found[name]}, limit {limit}' for name, limit in LIMITS.items()
            if (found[name] < limit if name == 'repeat_ms' else found[name] > limit)]


def compose(folder):
    """Write every piece, and return [(title, composer, note, path)]. Raises if one asks too much of the piano."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    out = []
    for title, write, note, *after in PIECES + RHYTHMS:
        path = folder / f'{library._slug(title)}.mid'
        library.write_midi(write(), path)
        piece = library.read_midi(path)
        found, facts = demands(piece), library.check(piece)
        print(f"{library._clock(piece['duration'])}  {title}: {facts['facts']['notes']} notes, {found}", *facts['warnings'])
        if wrong := problems(found):
            raise SystemExit(f'{title}: ' + '; '.join(wrong))
        out.append((title, ' / '.join([*after, COMPOSER]), note, path))
    return out


def install(root=library.ROOT):
    """Add the pieces and their playlist. Running it again replaces them and leaves everything else alone."""
    root, songs = Path(root), {}
    with tempfile.TemporaryDirectory() as folder:
        for title, composer, note, path in compose(folder):
            identity = f'{library._slug(composer)}-{library._slug(title)}'
            entries = library.load_manifest(root)
            data = path.read_bytes()
            entry = next((e for e in entries if e['id'] == identity), None)
            if entry and entry['sha256'] != hashlib.sha256(data).hexdigest():
                library._save_manifest([e for e in entries if e is not entry], root)
            library.register(path, title, composer, root=root, method='composed by code', genre='experimental',
                             license=library.MAESTRO_LICENSE if composer.startswith('Claude') else 'original', source='scripts/superhuman')
            if any(title == p[0] for p in PIECES):
                songs[identity] = note
    for name, value in (('curated.json', dict(about=ABOUT, songs=songs)),
                        ('playlists.json', {piece: place for place, piece in enumerate(songs, 1)})):
        target = root / name
        lists = json.loads(target.read_text()) if target.exists() else {}
        lists[PLAYLIST] = value
        temporary = target.with_suffix('.tmp')
        temporary.write_text(json.dumps(lists, ensure_ascii=False, indent=1))
        temporary.replace(target)
