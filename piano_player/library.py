"""Performed piano MIDI files: collect, check and play them through the existing engine.

    uv run python -m piano_player.library fetch             # human classical recordings (MAESTRO)
    uv run python -m piano_player.library add FILE_OR_URL   # a .mid, or solo-piano audio to transcribe
    uv run python -m piano_player.library add-list songs.txt  # lines of: file or URL | title | composer
    uv run python -m piano_player.library list
    uv run python -m piano_player.library play "clair" --output pianodisc

Files and manifest.json live outside the repository. MIDI is stored as captured:
timing, velocities and pedal are never quantized or normalized.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import csv
import hashlib
import io
import json
from pathlib import Path
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import urllib.request
import zipfile

import mido

ROOT = Path.home() / 'Library/Application Support/Piano Player/Library'
AUDIO = {'.wav', '.flac', '.mp3', '.m4a', '.aif', '.aiff', '.ogg'}
RING_OUT = 2.5      # seconds of resonance kept between pieces
MAESTRO_URL = ('https://storage.googleapis.com/magentadata/datasets/maestro/'
               'v3.0.0/maestro-v3.0.0-midi.zip')
MAESTRO_LICENSE = 'CC BY-NC-SA 4.0 (personal, non-commercial use)'
# title, composer, dataset title, year, optional (start, end) seconds within the recording
MAESTRO_PICKS = [
    ('Clair de Lune', 'Claude Debussy', 'SuiteBergamasque', 2006, (474.0, 735.0)),
    ("Reflets dans l'eau", 'Claude Debussy', 'Images, Book I, "Reflets dans l\'eau"', 2008, None),
    ('Pagodes', 'Claude Debussy', 'Pagodas from Estampes No. 1', 2008, None),
    ('Des pas sur la neige', 'Claude Debussy', 'Prelude No. 6, Book I, "Des pas sur la neige"', 2018, None),
    ('Nocturne in E-flat Major, Op. 9 No. 2', 'Frédéric Chopin', 'Nocturne Op. 9 No. 2 in E-flat Major', 2011, None),
    ('Nocturne in C-sharp Minor, Op. posth.', 'Frédéric Chopin', 'Nocturne in C-Sharp Minor, Op. Posth.', 2014, None),
    ('Nocturne in D-flat Major, Op. 27 No. 2', 'Frédéric Chopin', 'Nocturne Op. 27 No. 2 in D-flat Major', 2017, None),
    ('Nocturne in F-sharp Major, Op. 15 No. 2', 'Frédéric Chopin', 'Nocturne in F-sharp Major, Op. 15, No. 2', 2008, None),
    ('Berceuse, Op. 57', 'Frédéric Chopin', 'Berceuse in D-Flat Major, Op. 57', 2014, None),
    ('Impromptu in G-flat Major, Op. 90 No. 3', 'Franz Schubert', 'Impromptu Op. 90 No. 3 in G-flat Major, D. 899', 2017, None),
    ('Impromptu in E-flat Major, Op. 90 No. 2', 'Franz Schubert', 'Impromptu Op. 90 No. 2 in E-flat Major, D. 899', 2017, None),
    ('Un Sospiro', 'Franz Liszt', 'Concert Etude No. 3 in D-flat Major, "Un Sospiro", S. 144/3', 2011, None),
    ("Au bord d'une source", 'Franz Liszt', "Au bord d'une source", 2013, None),
    ('Widmung', 'Robert Schumann / Franz Liszt', 'Widmung', 2008, None),
    ('Prelude in D Major, Op. 23 No. 4', 'Sergei Rachmaninoff', 'Prelude in D Major, Op. 23, No. 4', 2014, None),
    ('Prelude in G-sharp Minor, Op. 32 No. 12', 'Sergei Rachmaninoff', 'Prelude in G-Sharp Minor,Op. 32 No. 12', 2011, None),
    ('Prelude and Fugue in E Major, BWV 854', 'Johann Sebastian Bach', 'Prelude and Fugue in E Major, WTC I, BWV 854', 2017, None),
    ('Ballade No. 1 in G Minor', 'Frédéric Chopin', 'Ballade No. 1 in G Minor, Op. 23', 2004, None),
    ('Ballade No. 2 in F Major', 'Frédéric Chopin', 'Ballade No. 2 in F Major, Op. 38', 2017, None),
    ('Ballade No. 3 in A-flat Major', 'Frédéric Chopin', 'Ballade No. 3 in A-flat Major, Op. 47', 2011, None),
    ('Ballade No. 4 in F Minor', 'Frédéric Chopin', 'Ballade No. 4 in F Minor, Op. 52', 2014, None),
    ('Heroic Polonaise, Op. 53', 'Frédéric Chopin', 'Polonaise Op. 53 in A-flat Major', 2011, None),
    ('Barcarolle, Op. 60', 'Frédéric Chopin', 'Barcarolle, Op. 60', 2013, None),
    ('Andante Spianato and Grande Polonaise', 'Frédéric Chopin', 'Andante spianato et grande polonaise brillante, Op. 22', 2014, None),
    ('Revolutionary Étude, Op. 10 No. 12', 'Frédéric Chopin', 'Etude Op. 10 No. 12 in C Minor', 2011, None),
    ('Black Keys Étude, Op. 10 No. 5', 'Frédéric Chopin', 'Etude Op. 10 No. 5 in G-flat Major', 2017, None),
    ('Étude, Op. 10 No. 4', 'Frédéric Chopin', 'Etude Op. 10 No. 4 in C-sharp Minor', 2017, None),
    ('Aeolian Harp Étude, Op. 25 No. 1', 'Frédéric Chopin', 'Etude Op. 25 No. 1 in A-flat Major', 2017, None),
    ('Winter Wind Étude, Op. 25 No. 11', 'Frédéric Chopin', 'Etude Op. 25 No. 11 in A Minor', 2011, None),
    ('Ocean Étude, Op. 25 No. 12', 'Frédéric Chopin', 'Etude Op. 25 No. 12 in C Minor', 2011, None),
    ('Nocturne in C Minor, Op. 48 No. 1', 'Frédéric Chopin', 'Nocturne Op. 48 No. 1 in C Minor', 2015, None),
    ('Nocturne in C-sharp Minor, Op. 27 No. 1', 'Frédéric Chopin', 'Nocturne in C-sharp Minor, Op. 27 No. 1', 2017, None),
    ('Nocturne in B Major, Op. 9 No. 3', 'Frédéric Chopin', 'Nocturne in B Major, Op. 9, No. 3', 2014, None),
    ('Nocturne in F Major, Op. 15 No. 1', 'Frédéric Chopin', 'Nocturne Op. 15 No. 1 in F Major', 2015, None),
    ('La Campanella', 'Franz Liszt', 'Grandes études de Paganini, No. 3 "La campanella", S.141/3', 2017, None),
    ('Hungarian Rhapsody No. 2', 'Franz Liszt', 'Hungarian Rhapsody No. 2 in C-sharp Minor, S. 244/2', 2015, None),
    ('Hungarian Rhapsody No. 6', 'Franz Liszt', 'Hungarian Rhapsody No. 6, S.244/6', 2017, None),
    ('Mephisto Waltz No. 1', 'Franz Liszt', 'Mephisto Waltz No. 1, S.514', 2014, None),
    ('Liebestod (Wagner)', 'Franz Liszt', 'Tristan and Isolde - Liebestod, S.447', 2017, None),
    ("L'isle joyeuse", 'Claude Debussy', "L'isle joyeuse, L. 106", 2018, None),
    ('Jardins sous la pluie', 'Claude Debussy', 'Jardins sous la pluie from Estampes', 2011, None),
    ("Poissons d'or", 'Claude Debussy', 'Images, Book II, "Poissons d\'or"', 2008, None),
    ('Prelude in C-sharp Minor, Op. 3 No. 2', 'Sergei Rachmaninoff', 'Prelude Op. 3 No. 2 in C-sharp Minor', 2018, None),
    ('Prelude in B Minor, Op. 32 No. 10', 'Sergei Rachmaninoff', 'Prelude Op. 32, No. 10', 2004, None),
    ('Étude-Tableau in E-flat Minor, Op. 39 No. 5', 'Sergei Rachmaninoff', 'Etude-Tableaux Op. 39 No. 5 in E-flat Minor', 2008, None),
    ('Impromptu in C Minor, Op. 90 No. 1', 'Franz Schubert', 'Impromptu Op. 90 No. 1 in C Minor, D. 899', 2017, None),
    ('Impromptu in A-flat Major, Op. 90 No. 4', 'Franz Schubert', 'Impromptu Op. 90 No. 4 in A-flat Major', 2008, None),
    ('Moment Musical in F Minor', 'Franz Schubert', 'Moment Musicaux in F Minor, Op. 94 No. 3', 2008, None),
    ('Waldstein Sonata, first movement', 'Ludwig van Beethoven', 'Sonata No. 21 in C major, Op. 53, “Waldstein,” I. Allegro con brio', 2014, None),
    ('Appassionata Sonata, first movement', 'Ludwig van Beethoven', 'Sonata No. 23, Op. 57 in F Minor, "Appassionata", I. Allegro assai', 2017, None),
    ('Sonata in B-flat Major, K. 333, first movement', 'Wolfgang Amadeus Mozart', 'Sonata in B-flat Major, K. 333, I. Allegro', 2017, None),
    ('Italian Concerto', 'Johann Sebastian Bach', 'Italian Concerto, BWV 971', 2018, None),
    ('Sonata in D Minor, K. 141', 'Domenico Scarlatti', 'Sonata in D Minor, K. 141', 2018, None),
    ('Sonata in F Minor, K. 466', 'Domenico Scarlatti', 'Sonata in F Minor, K. 466', 2017, None),
    ('Sonata in A Major, K. 208', 'Domenico Scarlatti', 'Sonata in A Major, K. 208', 2014, None),
    ('Sonata in D Minor, K. 213', 'Domenico Scarlatti', 'Sonata in D Minor, K. 213', 2018, None),
    ('Triana', 'Isaac Albéniz', "Triana from 'Iberia'", 2004, None),
    ('Chaconne in G Major', 'George Frideric Handel', 'Chaconne in G Major, HWV 435', 2018, None),
]


# --- MIDI <-> playable piece ----------------------------------------------------------

def read_midi(source):
    """Return {notes, pedals, duration} in performed seconds, honoring every tempo change."""
    midi = source if isinstance(source, mido.MidiFile) else mido.MidiFile(str(source))
    if midi.type == 2:
        raise ValueError('Asynchronous (type 2) MIDI is not one performance')
    now, held, notes, pedals = 0.0, {}, [], []

    def release(key):
        if key in held:
            start, velocity = held.pop(key)
            if now > start:
                notes.append(dict(pitch=key[1], velocity=velocity, start=start, duration=now - start))

    for message in midi:
        now += message.time
        if message.is_meta or getattr(message, 'channel', 9) == 9:
            continue    # channel 10 is percussion
        if message.type == 'note_on' and message.velocity:
            key = (message.channel, message.note)
            release(key)    # a re-strike ends the previous note
            held[key] = (now, message.velocity)
        elif message.type in ('note_on', 'note_off'):
            release((message.channel, message.note))
        elif message.type == 'control_change' and message.control == 64:
            if not pedals or pedals[-1]['value'] != message.value:
                pedals.append(dict(time=now, value=message.value))
    for key in list(held):
        release(key)
    if not notes:
        raise ValueError('No piano notes found')
    return _finish(notes, pedals)


def _finish(notes, pedals):
    notes = sorted(notes, key=lambda n: (n['start'], n['pitch']))
    end = max(n['start'] + n['duration'] for n in notes)
    # The pedal may outlast the last key, but never leave it down (or wait on silence).
    pedals = [p for p in pedals if p['time'] <= end + 4]
    if pedals and pedals[-1]['value']:
        pedals.append(dict(time=max(end + 1.5, pedals[-1]['time']), value=0))
    return dict(notes=notes, pedals=pedals,
                duration=max([end] + [p['time'] for p in pedals[-1:]]))


def excerpt(piece, start, end):
    """Cut one movement out of a longer recording, carrying in the pedal state."""
    notes = [dict(n, start=n['start'] - start) for n in piece['notes'] if start <= n['start'] < end]
    before = [p for p in piece['pedals'] if p['time'] <= start]
    pedals = [dict(time=0.0, value=before[-1]['value'])] if before else []
    pedals += [dict(p, time=p['time'] - start) for p in piece['pedals'] if start < p['time'] < end]
    return _finish(notes, pedals)


def write_midi(piece, path):
    """Write performed seconds at about half-millisecond resolution."""
    from .render import messages
    midi = mido.MidiFile(ticks_per_beat=960)
    track = midi.add_track()
    track.append(mido.MetaMessage('set_tempo', tempo=500_000))
    previous = 0
    for message in messages(piece):
        tick = round(message.time * 1920)
        track.append(message.copy(time=tick - previous))
        previous = tick
    midi.save(path)


def check(piece):
    """Measured facts plus warnings worth a listen. This does not judge musicality."""
    notes, pedals = piece['notes'], piece['pedals']
    velocities = sorted(n['velocity'] for n in notes)
    chords = sum(1 for a, b in zip(notes, notes[1:]) if 0 < b['start'] - a['start'] < .03)
    sounding, gap, gap_at = notes[0]['start'], 0.0, 0.0
    for n in notes:
        if n['start'] - sounding > gap:
            gap, gap_at = n['start'] - sounding, sounding
        sounding = max(sounding, n['start'] + n['duration'])
    by_pitch, fast = {}, 0
    for n in notes:
        fast += n['start'] - by_pitch.get(n['pitch'], -9) < .065
        by_pitch[n['pitch']] = n['start']
    facts = dict(notes=len(notes), pedal_events=len(pedals),
                 velocity_p5=velocities[len(velocities) // 20], velocity_median=velocities[len(velocities) // 2],
                 velocity_p95=velocities[len(velocities) * 19 // 20], spread_chord_onsets=chords,
                 longest_keys_up_gap=round(gap, 2), repeats_under_65ms=fast)
    warnings = []
    if any(not 21 <= n['pitch'] <= 108 for n in notes):
        warnings.append('notes outside the piano range')
    if len(set(velocities)) < 8:
        warnings.append('flat dynamics: probably not a performance')
    if not chords:
        warnings.append('every onset is on a grid: probably quantized')
    if not pedals:
        warnings.append('no sustain pedal')
    if gap > 8:
        warnings.append(f'{gap:.0f}s with no keys down at {gap_at:.0f}s')
    if max(n['duration'] for n in notes) > 30:
        warnings.append('a key is held for over 30s')
    if fast > len(notes) * .01:
        warnings.append(f'{fast} key repeats faster than a piano action allows')
    return dict(facts=facts, warnings=warnings)


CLASSICAL = {'Claude Debussy', 'Domenico Scarlatti', 'George Frideric Handel', 'Isaac Albéniz', 'Edvard Grieg', 'Erik Satie', 'Felix Mendelssohn', 'Franz Liszt', 'Franz Schubert',
             'Frédéric Chopin', 'George Gershwin', 'Johann Sebastian Bach', 'Johannes Brahms',
             'Ludwig van Beethoven', 'Maurice Ravel', 'Pyotr Ilyich Tchaikovsky', 'Robert Schumann',
             'Robert Schumann / Franz Liszt', 'Sergei Rachmaninoff', 'Wolfgang Amadeus Mozart'}

CALM, LIVELY = 2.7, 5.1      # 40% and 75% points of the first 224 pieces


def browse(entry):
    """Genre and mood for browsing. Mood is only how many notes are struck, and how firmly."""
    facts = entry['check']['facts']
    energy = facts['notes'] / max(entry['duration'], 1) * (facts['velocity_median'] / 64) ** 2
    return dict(genre=entry.get('genre') or ('classical' if entry['composer'] in CLASSICAL else 'modern'),
                mood='calm' if energy < CALM else 'lively' if energy >= LIVELY else 'flowing')


# --- Collection -----------------------------------------------------------------------

def load_manifest(root=ROOT):
    try:
        return json.loads((Path(root) / 'manifest.json').read_text())
    except FileNotFoundError:
        return []


def _save_manifest(entries, root):
    temporary = Path(root) / 'manifest.json.tmp'
    temporary.write_text(json.dumps(entries, indent=2, ensure_ascii=False))
    temporary.replace(Path(root) / 'manifest.json')


def _slug(text):
    text = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', text).strip('-')


def register(midi_path, title, composer, *, root=ROOT, **details):
    """Validate, copy and index one MIDI file. Adding the same file twice is a no-op."""
    root, data = Path(root), Path(midi_path).read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    entries = load_manifest(root)
    for entry in entries:
        if entry['sha256'] == digest:
            return entry, False
    piece = read_midi(midi_path)
    identity = f'{_slug(composer) or "unknown"}-{_slug(title)}'
    if any(e['id'] == identity for e in entries):
        identity += '-' + digest[:6]
    root.mkdir(parents=True, exist_ok=True)
    (root / f'{identity}.mid').write_bytes(data)
    entry = dict(id=identity, title=title, composer=composer, file=f'{identity}.mid', sha256=digest,
                 duration=round(piece['duration'], 2), **details, check=check(piece), reviewed=False,
                 added=datetime.now(timezone.utc).isoformat(timespec='seconds'))
    entry.update(browse(entry))
    _save_manifest(sorted(entries + [entry], key=lambda e: (e['composer'], e['title'])), root)
    return entry, True


def _names(path):
    """Guess 'Composer - Title' from a file name, dropping YouTube ids and suffixes."""
    stem = re.sub(r'\s*\[[\w-]{11}\]', '', path.stem)
    stem = re.sub(r'\s*\((official|piano solo|visuali)[^)]*\)', '', stem, flags=re.I)
    composer, dash, title = stem.partition(' - ')
    return (title.strip(), composer.strip()) if dash else (stem.strip(), 'Unknown')


def transcribe(audio, output):
    """Solo-piano audio to expressive MIDI, in an isolated environment (Transkun)."""
    # Newer torch releases removed torch.jit.script, which Transkun still needs.
    subprocess.run(['uvx', '--python', '3.11', '--with', 'setuptools<81', '--with', 'torch==2.9.1',
                    '--with', 'torchaudio==2.9.1', 'transkun', str(audio), str(output)], check=True)


def download(url, folder):
    """Fetch a recording's best audio with yt-dlp."""
    subprocess.run(['yt-dlp' if shutil.which('yt-dlp') else 'uvx', *([] if shutil.which('yt-dlp') else ['yt-dlp']),
                    '--quiet', '--no-warnings', '--no-playlist', '-x', '--audio-format', 'wav',
                    '-o', str(Path(folder) / 'audio.%(ext)s'), url], check=True)
    return Path(folder) / 'audio.wav'


def _prepare(item, folder):
    """Turn one path or URL into a MIDI file, returning (midi path, method)."""
    Path(folder).mkdir()
    path = download(item, folder) if item.startswith('http') else Path(item).expanduser().resolve()
    if path.suffix.lower() not in AUDIO:
        return path, 'imported MIDI'
    midi = Path(folder) / 'transcription.mid'
    transcribe(path, midi)
    path.unlink() if item.startswith('http') else None
    return midi, 'transkun'


def add(items, *, root=ROOT):
    """Import (path or URL, title, composer, source) items; conversions run three at a time."""
    known = {e['source'] for e in load_manifest(root)}
    with tempfile.TemporaryDirectory() as folder, ThreadPoolExecutor(3) as pool:
        jobs = []
        for number, (item, title, composer, source) in enumerate(items):
            source = source or (item if item.startswith('http') else f'user file: {Path(item).name}')
            if item.startswith('http') and source in known:
                continue
            guess = _names(Path(item)) if not item.startswith('http') else (item, 'Unknown')
            jobs.append((item, title or guess[0], composer or guess[1], source,
                         pool.submit(_prepare, item, Path(folder) / str(number))))
        for item, title, composer, source, job in jobs:
            try:
                midi, method = job.result()
                yield register(midi, title, composer, root=root, source=source,
                               license='user supplied; personal use', method=method)
            except (subprocess.CalledProcessError, OSError, ValueError, EOFError) as exc:
                print(f'- {composer}: {title} failed: {exc}', file=sys.stderr, flush=True)


def read_list(path):
    """Each line: path or URL | title | composer. Blank lines and # comments are skipped."""
    for line in Path(path).read_text().splitlines():
        if line.strip() and not line.startswith('#'):
            item, title, composer = (part.strip() for part in line.split('|'))
            yield item, title, composer, None


def fetch_maestro(root=ROOT):
    """Add the curated human Disklavier recordings from the MAESTRO v3 dataset."""
    with urllib.request.urlopen(MAESTRO_URL, timeout=300) as response:
        archive = zipfile.ZipFile(io.BytesIO(response.read()))
    prefix = 'maestro-v3.0.0/'
    rows = list(csv.DictReader(io.TextIOWrapper(archive.open(prefix + 'maestro-v3.0.0.csv'), 'utf-8')))
    for title, composer, dataset_title, year, span in MAESTRO_PICKS:
        row = next(r for r in rows if r['canonical_title'].strip() == dataset_title
                   and r['canonical_composer'] == composer and int(r['year']) == year)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'recording.mid'
            path.write_bytes(archive.read(prefix + row['midi_filename']))
            if span:
                write_midi(excerpt(read_midi(path), *span), path)
            yield register(path, title, composer, root=root, license=MAESTRO_LICENSE,
                           source=f"MAESTRO v3.0.0: {row['midi_filename']}",
                           method='captured from a human pianist on a Disklavier')


def find(query, entries):
    words = _slug(query or '').split('-')
    return [e for e in entries if all(w in _slug(f"{e['composer']} {e['title']}") for w in words)]


# --- Playback through the existing engine ---------------------------------------------

def playable(entry, *, root=ROOT, softest=1, switch_pedal=False):
    """Build the piece the engine plays. `softest` lifts only the quiet end for a real action."""
    piece = read_midi(Path(root) / entry['file'])
    if softest > 1:
        for note in piece['notes']:
            note['velocity'] = round(softest + (note['velocity'] - 1) * (127 - softest) / 126)
    if switch_pedal:    # PianoDisc is up/down only: skip the redundant half-pedal stream
        down, changes = False, []
        for p in piece['pedals']:
            if (p['value'] >= 64) != down:
                down = not down
                changes.append(dict(p, value=127 if down else 0))
        piece['pedals'] = changes
    return dict(piece, duration=piece['duration'] + RING_OUT, seed=0, character=entry['title'],
                blueprint='library', tonic=0, library_id=entry['id'],
                title=entry['title'], composer=entry['composer'])


def queue_settings(command, root=ROOT):
    """Validate the engine's `library` command into settings that identify its queue."""
    ids, softest = command.get('piece_ids'), command.get('softest', 1)
    known = {e['id'] for e in load_manifest(root)}
    if not isinstance(ids, list) or not ids or not all(isinstance(i, str) and i in known for i in ids):
        raise ValueError('That library piece is not available')
    if type(softest) is not int or not 1 <= softest <= 64:
        raise ValueError('softest must be between 1 and 64')
    return 'library', tuple(ids), softest, command.get('output_mode') == 'pianodisc', str(root)


def queued_piece(settings, index):
    """The piece at a queue position; the queue repeats."""
    _, ids, softest, switch_pedal, root = settings
    entry = next(e for e in load_manifest(root) if e['id'] == ids[index % len(ids)])
    return playable(entry, root=root, softest=softest, switch_pedal=switch_pedal)


class _Commands:
    """Line iterator standing in for the desktop app's command pipe."""

    def __init__(self):
        self._lines = queue.Queue()

    def send(self, **command):
        self._lines.put(json.dumps(command))

    def __iter__(self):
        return iter(self._lines.get, None)


class _Events:
    """Announce each title and show errors from the engine's event stream."""

    current = None

    def write(self, text):
        if not text.startswith('PLAYER_EVENT '):
            return
        event = json.loads(text[13:])
        if event['state'] == 'error':
            print(event.get('message'), file=sys.stderr)
        elif event.get('library_id') and event['library_id'] != self.current:
            self.current = event['library_id']
            print(f"♪ {event['composer']}: {event['title']}  ({_clock(event['duration'])})", flush=True)

    def flush(self):
        pass


def _clock(seconds):
    return f'{int(seconds) // 60}:{int(seconds) % 60:02d}'


def play(entries, output, softest, root=ROOT):
    import threading
    from .desktop import DesktopEngine
    commands, events = _Commands(), _Events()
    engine = DesktopEngine(stdin=commands, stdout=events, library_root=root)
    ids = [e['id'] for e in entries]
    print('Enter = pause/resume · n = next · b = previous · a number = seek to that second · q = quit')

    def start(index):
        index %= len(ids)
        commands.send(command='library', piece_ids=ids[index:] + ids[:index], output_mode=output, softest=softest)

    def keyboard():
        paused = False
        for line in sys.stdin:
            key = line.strip().lower()
            if key == 'q':
                break
            if key in ('n', 'b'):
                start((ids.index(events.current) if events.current else 0) + (1 if key == 'n' else -1))
                paused = False
            elif key == '':
                commands.send(command='resume' if paused else 'pause')
                paused = not paused
            elif key.isdigit():
                commands.send(command='seek', seconds=int(key))
        commands.send(command='quit')

    commands.send(command='volume', value=1)      # play the MIDI's own dynamics
    start(0)
    threading.Thread(target=keyboard, daemon=True).start()
    engine.run()


def main(argv=None):
    parser = argparse.ArgumentParser(prog='piano_player.library', description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--root', type=Path, default=ROOT)
    actions = parser.add_subparsers(dest='action', required=True)
    actions.add_parser('fetch', help='add curated human recordings from MAESTRO')
    adding = actions.add_parser('add', help='import MIDI, or transcribe solo-piano audio')
    adding.add_argument('files', nargs='+')
    adding.add_argument('--title')
    adding.add_argument('--composer')
    adding.add_argument('--source')
    actions.add_parser('add-list', help='import lines of: file or URL | title | composer').add_argument('file')
    listing = actions.add_parser('list')
    listing.add_argument('query', nargs='?')
    playing = actions.add_parser('play', help='play matching pieces continuously')
    playing.add_argument('query', nargs='?')
    playing.add_argument('--output', choices=['instrument', 'midi', 'both', 'pianodisc'], default='instrument')
    playing.add_argument('--shuffle', action='store_true')
    playing.add_argument('--softest', type=int, default=1, metavar='VELOCITY',
                         help='raise the quietest notes to this velocity, for a piano that drops soft ones')
    args = parser.parse_args(argv)

    if args.action in ('fetch', 'add', 'add-list'):
        if args.action == 'fetch':
            added = fetch_maestro(args.root)
        elif args.action == 'add-list':
            added = add(read_list(args.file), root=args.root)
        else:
            if len(args.files) > 1 and args.title:
                parser.error('--title needs a single file')
            added = add([(f, args.title, args.composer, args.source) for f in args.files], root=args.root)
        for entry, new in added:
            print(('+ ' if new else '= ') + f"{entry['composer']}: {entry['title']}",
                  *(f'\n    ! {w}' for w in entry['check']['warnings']), flush=True)
        return
    entries = find(args.query, load_manifest(args.root))
    if not entries:
        sys.exit('Nothing matches. Run `fetch` or `add` first, or try another search.')
    if args.action == 'list':
        for e in entries:
            flag = '  ! ' + '; '.join(e['check']['warnings']) if e['check']['warnings'] else ''
            print(f"{_clock(e['duration'])}  {e['composer']}: {e['title']}{flag}")
        return
    if not 1 <= args.softest <= 64:
        parser.error('--softest must be between 1 and 64')
    if args.shuffle:
        import random
        random.shuffle(entries)
    play(entries, args.output, args.softest, args.root)


if __name__ == '__main__':
    main()
