"""Take a library song from another recording. It keeps its id, so favorites and playlists still work.

    PYTHONPATH=. uv run --no-sync python transcribe/swap.py LIBRARY_ID VIDEO_ID PERFORMER

Points the song and every list that has it at the new video, and keeps the old notes in .local/replaced/. The new notes
arrive with collect.py, once the video has been converted. Add it to a list if no list had the song.
"""
import json
from pathlib import Path
import re
import shutil
import sys

from piano_player import library

ROOT = Path(__file__).resolve().parents[1]
YOUTUBE = 'https://www.youtube.com/watch?v='


def main(piece, video, performer):
    entries = library.load_manifest()
    entry = next(e for e in entries if e['id'] == piece)
    old = entry.get('source', '').removeprefix(YOUTUBE)
    kept = ROOT / '.local/replaced'
    kept.mkdir(parents=True, exist_ok=True)
    shutil.copy(library.ROOT / entry['file'], kept)
    listed = []
    for file in sorted((library.ROOT / 'jobs').glob('*.json')):
        jobs = json.loads(file.read_text())
        found = [job for job in jobs if isinstance(job, dict) and job['id'] == old]
        for job in found:
            job.update(id=video, performer=performer)
        if found:
            file.write_text(json.dumps(jobs, ensure_ascii=False, indent=1))
            listed.append(file.name)
    clip = re.fullmatch(r'(.{11})_(\d+)-\d+', video)        # part of a video, whose list also needs `video`, `start` and `end`
    entry.update(source=YOUTUBE + (f'{clip[1]}&t={clip[2]}' if clip else video), performer=performer, method='transkun', license='personal use only')
    library._save_manifest(entries, library.ROOT)
    print(piece, '->', video, 'in', ', '.join(listed) or 'no list')


if __name__ == '__main__':
    main(*sys.argv[1:])
