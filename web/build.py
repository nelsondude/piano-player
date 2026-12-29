"""Export the MIDI library as small event files for the web player.

    uv run --no-sync python web/build.py        (from the repository root)

Each song is the exact message stream the Mac app sends to PianoDisc:
milliseconds since the previous event, key and velocity for each, where key 64+128 is the pedal. In a .notes file
the key and velocity are one byte each, and the milliseconds use 7 bits a byte, with the top bit set when more follow.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from datetime import datetime
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parent / 'transcribe')]
from piano_player import library                             # noqa: E402
from piano_player.pianodisc import NOTE_ON, message_bytes   # noqa: E402
from piano_player.render import messages                    # noqa: E402

import youtube                                              # noqa: E402

PEDAL = 64 + 128

PART, OVERLAP = 20, 0.05        # seconds
PARTS = {'bass': 'Bass', 'drums': 'Drums', 'vocals': 'Voice', 'guitar': 'Guitar'}     # a backing track that is only this
LIMIT = 900e6                   # bytes of backing tracks; Vercel Blob is free up to 1 GB

def channels(source):
    """2, or 1 for a track not yet made again by `split.py widen`."""
    return int(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=channels', '-of', 'csv=p=0', source],
                              capture_output=True, text=True, check=True).stdout.strip().strip(','))


def pack(sources, length, target):
    """Cut accompaniment into overlapping AAC parts in one file: a header size, a JSON header, then the parts.
    `sources` is the whole of it, or the voice and the band, which the player can play apart.

    Safari's decoder slows down sharply with length, so the player decodes the parts one by one and crossfades them.
    """
    tracks = []
    with tempfile.TemporaryDirectory() as folder:
        piece = Path(folder) / 'part.m4a'
        for source in sources:
            tracks.append([])
            mono = channels(source) == 1
            for start in range(0, max(1, round(length + .49)), PART):
                begin = max(0, start - OVERLAP)
                subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', source, '-af',
                                f'atrim={begin}:{start + PART + OVERLAP},asetpts=PTS-STARTPTS,alimiter=limit=0.8:level=0',
                                '-ar', '44100', '-c:a', 'aac_at', '-b:a', '48k' if mono else '80k', piece], check=True)
                tracks[-1].append(piece.read_bytes())
    sizes = [[len(p) for p in parts] for parts in tracks]
    header = json.dumps(dict(part=PART, overlap=OVERLAP, seconds=length, sizes=sizes[0], **({'band': sizes[1]} if sizes[1:] else {}))).encode()
    parts = sum(tracks, [])
    temporary = target.with_suffix('.tmp')
    temporary.write_bytes(len(header).to_bytes(4, 'little') + header + b''.join(parts))
    temporary.replace(target)


def pasted():
    """The recordings that came through the site's "Add songs from YouTube". Their lists stay when a request is cleared."""
    return {youtube.source(song) for file in (library.ROOT / 'jobs').glob('web-*.json') for song in json.loads(file.read_text())}


def events(piece):
    flat, last = [], 0
    for message in messages(piece):
        encoded = message_bytes(message)
        if encoded is None:
            continue
        status, (key, value) = encoded
        now = max(last, round(message.time * 1000))
        flat += [now - last, key if status == NOTE_ON else PEDAL, value]
        last = now
    return flat


def compact(flat):
    out = bytearray()
    for wait, key, value in zip(*[iter(flat)] * 3):
        while wait > 127:
            out.append(wait & 127 | 128)
            wait >>= 7
        out += bytes((wait, key, value))
    return bytes(out)


def main():
    songs = HERE / 'public/songs'
    packs = HERE / 'backing'                    # goes to Vercel Blob, not into the deployment
    songs.mkdir(parents=True, exist_ok=True)
    packs.mkdir(exist_ok=True)
    skip = {line.split('#')[0].strip() for line in (HERE / 'exclude.txt').read_text().splitlines()} - {''}
    catalog, about, boxed = [], {}, pasted()
    try:                                        # {playlist name: {piece id: position}}
        playlists = json.loads((library.ROOT / 'playlists.json').read_text())
    except FileNotFoundError:
        playlists = {}
    try:                                        # {piece id: seconds}
        backing = json.loads((library.ROOT / 'accompaniment.json').read_text())
    except FileNotFoundError:
        backing = {}
    try:
        mostly = json.loads((library.ROOT / 'backing.json').read_text())
    except FileNotFoundError:
        mostly = {}
    try:                                        # {piece id: the piano's share of the sound}
        balance = json.loads((library.ROOT / 'balance.json').read_text())
    except FileNotFoundError:
        balance = {}
    try:                                        # {piece id: the voice's share of the backing, where it is also saved apart}
        voices = json.loads((library.ROOT / 'voices.json').read_text())
    except FileNotFoundError:
        voices = {}
    try:                                        # {piece id: {part: how it was made}}
        made = json.loads((library.ROOT / 'made.json').read_text())
    except FileNotFoundError:
        made = {}
    try:                                        # {playlist name: {id, tracks: [Spotify id by position]}}
        spotify = json.loads((library.ROOT / 'spotify.json').read_text())
    except FileNotFoundError:
        spotify = {}
    try:                                        # {playlist name: {about, songs: {piece id: note}}}
        curated = json.loads((library.ROOT / 'curated.json').read_text())
    except FileNotFoundError:
        curated = {}
    for entry in library.load_manifest():
        if entry['id'] in skip:
            continue
        piece = library.playable(entry, switch_pedal=True)
        notes = compact(events(piece))
        (songs / f"{entry['id']}.notes").write_bytes(notes)
        about[entry['id']] = dict(count=entry['check']['facts']['notes'], **({'album': entry['album']} if entry.get('album') else {}),
                                  **(made.get(entry['id']) or {'method': entry['method'][0].upper() + entry['method'][1:]}))
        lists = {name: order[entry['id']] for name, order in playlists.items() if entry['id'] in order}
        if entry.get('playlist'):
            lists.setdefault(entry['playlist'], entry['playlist_position'])
        catalog.append(dict(id=entry['id'], title=entry['title'], composer=entry['composer'],
                            **({'performer': entry['performer']} if entry.get('performer') else {}),
                            added=int(datetime.fromisoformat(entry['added']).timestamp()),
                            seconds=round(piece['duration'], 1), notes=hashlib.sha256(notes).hexdigest()[:8], **library.browse(entry), **({'lists': lists} if lists else {})))
        for name, position in lists.items():
            if name in spotify:
                catalog[-1]['spotify'] = spotify[name]['tracks'][position - 1]
        video = (entry.get('source') or '').partition('youtube.com/watch?v=')[2]
        if video:                               # the recording the notes came from
            catalog[-1]['youtube'] = video
        if entry.get('source') in boxed:
            catalog[-1]['pasted'] = True
        if 'Disklavier' in (entry.get('method') or ''):  # keys and pedal captured as played, not estimated
            catalog[-1]['captured'] = True
        if (length := backing.get(entry['id'])):        # other instruments
            catalog[-1].update(backing=True, seconds=round(max(piece['duration'], length), 1))
            if entry['id'] in balance:
                catalog[-1]['share'] = balance[entry['id']]
            if entry['id'] in voices:
                catalog[-1]['voice'] = voices[entry['id']]
            if name := PARTS.get(mostly.get(entry['id'])):
                catalog[-1]['part'] = name
    room = LIMIT
    left_out, waiting = [], []
    tracks = library.ROOT / 'accompaniment'
    for song in sorted((s for s in catalog if s.get('backing')), key=lambda s: (tracks / f"{s['id']}.m4a").stat().st_mtime):
        packed = packs / f"{song['id']}.band"
        sources = [library.ROOT / f"apart/{song['id']}.{part}.m4a" for part in ('voice', 'band')] if song.get('voice') else [tracks / f"{song['id']}.m4a"]
        room -= backing[song['id']] * 10700 * len(sources)      # what a packed second takes in stereo, at most
        if room < 0:                            # newest last, so what is already published stays
            del song['backing']
            left_out.append(song['title'])
            continue
        if not packed.exists() or packed.stat().st_mtime < max(source.stat().st_mtime for source in sources):
            waiting.append((sources, backing[song['id']], packed))
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda job: pack(*job), waiting))
    keep = {f"{s['id']}.band" for s in catalog if s.get('backing')}
    for stale in packs.glob('*.band'):
        if stale.name not in keep:
            stale.unlink()
    if subprocess.run(['node', 'upload.mjs'], cwd=HERE).returncode:
        print('Some backing tracks could not be uploaded; the next build tries again')
    try:                                        # {file name: version}
        uploaded = json.loads((packs / 'uploaded.json').read_text())
    except FileNotFoundError:
        uploaded = {}
    for song in catalog:
        if song.get('backing') and not (version := uploaded.get(f"{song['id']}.band")):
            del song['backing']                 # piano only until its track is there
        elif song.get('backing'):
            song['backing'] = version
    catalog.sort(key=lambda s: (s['title'].casefold(), s['composer'].casefold()))
    (songs / 'catalog.json').write_text(json.dumps(catalog, ensure_ascii=False, separators=(',', ':')))
    (songs / 'about.json').write_text(json.dumps(about, ensure_ascii=False, separators=(',', ':')))
    (songs / 'playlists.json').write_text(json.dumps({name: p['id'] for name, p in spotify.items()}, ensure_ascii=False))
    (songs / 'curated.json').write_text(json.dumps(curated, ensure_ascii=False, separators=(',', ':')))
    keep = {f"{s['id']}.notes" for s in catalog} | {'catalog.json', 'about.json', 'playlists.json', 'curated.json'}
    for stale in [*songs.glob('*.json'), *songs.glob('*.notes')]:
        if stale.name not in keep:
            stale.unlink()
    size = sum(f.stat().st_size for f in songs.iterdir())
    stored = sum(f.stat().st_size for f in packs.glob('*.band'))
    print(f'{len(catalog)} songs, {size / 1e6:.1f} MB, and {stored / 1e6:.1f} MB of backing tracks')
    if left_out:
        print('No room for the backing tracks of:', ', '.join(left_out))


if __name__ == '__main__':
    main()
