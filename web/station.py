"""Give the website new music from Aria.

    uv run --no-sync python web/station.py              # one new piece in each style, then publish
    uv run --no-sync python web/station.py --local      # the same without publishing, for the local preview

The station is one file, web/station.json, with the notes inside. Only the newest pieces stay, so it never grows.
"""
import argparse
import base64
import json
from pathlib import Path
import subprocess
import sys
import time

from build import HERE, compact, events
from piano_player import aria, library

KEEP = 28                       # about an hour of music, in 0.4 MB


def song(piece):
    return dict(id=f"aria-{piece['seed']}", title=piece['title'], composer=piece['composer'], aria=True,
                seconds=round(piece['duration'], 1), made=round(time.time()),
                **library.browse(dict(piece, check=library.check(piece))),
                data=base64.b64encode(compact(events(piece))).decode())


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--local', action='store_true')
    args = parser.parse_args()
    path = HERE / 'station.json'
    songs = json.loads(path.read_text()) if path.exists() else []
    generator, failed = aria.Generator(), 0
    for genre in aria.GENRES[1:]:
        try:
            songs.insert(0, song(aria.compose(genre, generator=generator)))
            print(songs[0]['title'], flush=True)
        except RuntimeError as error:
            failed += 1
            print(f'{genre}: {error}', file=sys.stderr)
    generator.close()
    if failed == len(aria.GENRES) - 1:
        raise SystemExit('No new pieces, so the station stays as it was')
    path.write_text(json.dumps(songs[:KEEP], ensure_ascii=False, separators=(',', ':')))
    if not args.local:
        subprocess.run(['node', 'station.mjs'], cwd=HERE, check=True)


if __name__ == '__main__':
    main()
