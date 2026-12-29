"""Copy finished MIDI and accompaniment from the M1 Max into the library. Safe to run at any time.

    PYTHONPATH=. uv run --no-sync python transcribe/collect.py        (from the repository root)
"""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

from piano_player import library
import youtube

WORK = Path(__file__).resolve().parents[1] / '.local/transcribe'
DETAILS = ('genre', 'album', 'performer', 'playlist', 'playlist_position')


def copy(folder, partial):
    (WORK / folder).mkdir(parents=True, exist_ok=True)
    subprocess.run(['rsync', '-a', f'--exclude={partial}', f'm1max:piano-library/{folder}/', str(WORK / folder)], check=True)


def recipes():
    """How each recording's notes and backing were made, from the M1 Max's running log: {song: {part: how}}"""
    subprocess.run(['rsync', '-a', 'm1max:piano-library/made.jsonl', str(WORK)], check=True)
    found = {}
    for line in (WORK / 'made.jsonl').read_text().splitlines():
        how = json.loads(line)
        found.setdefault(how.pop('id'), {})[how.pop('part')] = how
    return found


def seconds(path):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path],
                                capture_output=True, text=True, check=True).stdout)


def write(name, data):
    target = library.ROOT / name
    temporary = target.with_suffix('.tmp')
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=1))
    temporary.replace(target)


def replace(source, midi):
    """A song converted again, or now taken from another recording (see swap.py), keeps its entry but gets the new notes."""
    entries, data = library.load_manifest(), midi.read_bytes()
    entry = next((e for e in entries if e.get('source') == source), None)
    digest = hashlib.sha256(data).hexdigest()
    if not entry or entry['sha256'] == digest or any(e['sha256'] == digest for e in entries):
        return
    piece = library.read_midi(midi)
    (library.ROOT / entry['file']).write_bytes(data)
    entry.update(sha256=digest, duration=round(piece['duration'], 2), check=library.check(piece))
    entry.update(library.browse(entry))
    library._save_manifest(entries, library.ROOT)
    print('~', entry['composer'], '|', entry['title'])


def main():
    copy('meta', '*.part.json')                 # first, so that a song's notes are never older than what is said of them
    copy('midi', '*.part.mid')
    copy('accomp', '*.part.m4a')
    copy('apart', '*.part.m4a')
    how, made = recipes(), {}
    lengths_file = library.ROOT / 'accompaniment.json'
    lengths = json.loads(lengths_file.read_text()) if lengths_file.exists() else {}
    (library.ROOT / 'accompaniment').mkdir(exist_ok=True)
    (library.ROOT / 'apart').mkdir(exist_ok=True)
    playlists, mostly, balance, voices, duets = {}, {}, {}, {}, []
    sources = {entry.get('source'): entry['id'] for entry in library.load_manifest()}
    names = [file for file in sorted((library.ROOT / 'jobs').glob('*.json')) if file.name != 'lists.json']
    for job in [job for file in names for job in json.loads(file.read_text())]:
        midi, others = WORK / f"midi/{job['id']}.mid", WORK / f"accomp/{job['id']}.m4a"
        if not midi.exists():
            continue
        source = youtube.source(job)
        about = WORK / f"meta/{job['id']}.json"
        about = json.loads(about.read_text()) if about.exists() else {}
        backed = others.exists() and about.get('kind') != 'solo'
        known = sources.get(source)
        if known:
            replace(source, midi)
        if not backed and known in lengths:         # the check has since found it to be piano alone
            del lengths[known]
            (library.ROOT / f'accompaniment/{known}.m4a').unlink(missing_ok=True)
            print('- backing of', job['title'])
        entry, new = library.register(midi, job['title'], job['composer'], method='transkun', license='personal use only',
                                      source=source,
                                      **{key: job[key] for key in DETAILS if job.get(key)})
        if entry.get('source') == source and job['id'] in how:
            made[entry['id']] = {part: about for part, about in how[job['id']].items() if part == 'notes' or backed}
        if job.get('playlist'):
            playlists.setdefault(job['playlist'], {})[entry['id']] = job['playlist_position']
        if backed:
            if 'piano' in about.get('energy', {}):
                balance[entry['id']] = round(about['energy']['piano'], 3)
            parts = {name: part for name, part in about.get('energy', {}).items() if name != 'piano'}
            apart = 'leftover' in parts         # the voice was taken first, and the rest split after it
            voice, band = parts.get('vocals', 0) + parts.pop('leftover', 0), sum(p for name, p in parts.items() if name != 'vocals')
            if set(parts) == {'vocals'} or apart and band < .05:        # one singer and one piano
                duets.append(entry['id'])
            elif apart and voice > .02:
                voices[entry['id']] = round(voice / (voice + band), 3)
                for part in ('voice', 'band'):
                    made_there, kept = WORK / f"apart/{job['id']}.{part}.m4a", library.ROOT / f"apart/{entry['id']}.{part}.m4a"
                    if not kept.exists() or made_there.stat().st_mtime > kept.stat().st_mtime:
                        shutil.copyfile(made_there, kept)
            if parts and max(parts.values()) > .88 * sum(parts.values()):
                mostly[entry['id']] = max(parts, key=parts.get)
        track = library.ROOT / f"accompaniment/{entry['id']}.m4a"
        if backed and (entry['id'] not in lengths or others.stat().st_mtime > track.stat().st_mtime):   # new, or made again
            shutil.copyfile(others, track)
            lengths[entry['id']] = seconds(others)
        if new:
            print('+', entry['composer'], '|', entry['title'], '|', *entry['check']['warnings'])
    chosen = library.ROOT / 'curated.json'      # hand-picked playlists: {name: {about, songs: {piece id: note}, duets}}
    for name, picks in (json.loads(chosen.read_text()) if chosen.exists() else {}).items():
        playlists[name] = {piece: place for place, piece in enumerate(dict.fromkeys([*picks['songs'], *(duets if picks.get('duets') else [])]), 1)}
    write('playlists.json', playlists)
    write('accompaniment.json', lengths)
    write('made.json', made)                    # the models and settings behind a song's notes and backing
    write('balance.json', balance)              # the piano's share of the sound in the recording
    write('voices.json', voices)                # the voice's share of the backing, where the voice and the band are also apart
    write('backing.json', mostly)               # what is heard, where it is one thing: bass, drums, vocals, guitar or other
    print(len(library.load_manifest()), 'in the library')


if __name__ == '__main__':
    main()
