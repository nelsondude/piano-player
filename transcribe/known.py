"""Show what the library, or a song list, may already have of each requested song.

    python3 transcribe/known.py LIST

LIST is a song list (library/jobs/), a playlist (library/playlists/) or a wanted list (library/wanted/*.txt). Matches
share most title words, so they are candidates to judge, not proof: 'Waltz in B minor' is 'Waltz, Op. 69 No. 2'.
"""
import json
from pathlib import Path
import re
import sys
import unicodedata

LIBRARY = Path(__file__).resolve().parents[1] / 'library'
COMMON = set('a an the of in on and for to from by de la le les el du des un une o piano solo theme version op no '
             'major minor'.split())


def words(text):
    """Words in any script, without accents or the ones that say little."""
    text = unicodedata.normalize('NFKD', text.replace("'", '').replace('’', ''))
    text = ''.join(c for c in text if not unicodedata.combining(c)).casefold()
    every = set(re.findall(r'\w+', text))
    return every - COMMON or every


def read(path):
    """(title, composer, id) for every song."""
    if path.suffix == '.txt':
        for line in path.read_text().splitlines():
            if line.strip() and not line.startswith('#'):
                title, composer, *_ = [part.strip() for part in line.split('|')] + ['']
                yield title, composer, None
        return
    data = json.loads(path.read_text())
    for song in data['tracks'] if isinstance(data, dict) else data:
        yield song['title'], song.get('composer') or song.get('artist') or '', song['id']


def same(title, other):
    a, b = words(title), words(other)
    return len(a & b) >= .6 * min(len(a), len(b))


def main(path):
    path = Path(path).resolve()
    library = [(e['title'], e['composer'], f"{e['duration']:.0f}s, {e.get('performer') or e.get('playlist') or e['method']}", e['id'])
               for e in json.loads((LIBRARY / 'manifest.json').read_text())]
    have = {e.get('source', '').partition('watch?v=')[2] for e in json.loads((LIBRARY / 'manifest.json').read_text())}
    queued = [(title, composer, 'listed in ' + file.name, video) for file in sorted((LIBRARY / 'jobs').glob('*.json'))
              if file.name != 'lists.json' and file != path for title, composer, video in read(file)
              if video not in have]
    for title, composer, _ in read(path):
        print(f'{title} | {composer}')
        full = f'{title} {composer}'
        for other, maker, about, name in library + queued:
            if same(title, other) or words(maker) & words(composer) and len(words(full) & words(f'{other} {maker}')) >= 3:
                print(f'    {other} | {maker} | {about} | {name}')


if __name__ == '__main__':
    main(*sys.argv[1:])
