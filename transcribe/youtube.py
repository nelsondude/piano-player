"""Make a song list from a YouTube link: one song per chapter, per playlist entry, or for the whole video.

    python3 transcribe/youtube.py URL library/jobs/name.json [composer-first]

Titles and composers are guessed from YouTube's own text, as 'Title - Composer' unless told `composer-first`, so read and
correct the list before using it.
yt-dlp runs on the M1 Max. A song cut from a longer video has `video`, `start` and `end`, in seconds.
"""
import json
from pathlib import Path
import shlex
import subprocess
import sys


def names(text, channel):
    """'Title - Composer', as most track lists have it."""
    title, dash, composer = text.rpartition(' - ')
    return dict(title=title.strip(), composer=composer.strip()) if dash else dict(title=text.strip(), composer=channel)


def songs(about):
    if about.get('_type') == 'playlist':
        return [dict(id=entry['id'], **names(entry['title'], entry.get('channel') or 'Unknown'),
                     performer=entry.get('channel')) for entry in about['entries'] if entry.get('duration')]
    video, channel = about['id'], about['channel']
    chapters = about.get('chapters') or []
    if len(chapters) < 2:
        return [dict(id=video, **names(about['title'], channel), performer=channel)]
    return [dict(id=f"{video}_{int(c['start_time'])}-{int(c['end_time'])}", video=video, start=c['start_time'],
                 end=c['end_time'], **names(c['title'], channel), performer=channel) for c in chapters]


def source(song):
    """The address a library entry keeps of its recording."""
    return ('https://www.youtube.com/watch?v=' + song.get('video', song['id'])
            + (f"&t={int(song['start'])}" if 'start' in song else ''))


def lookup(url):
    """What YouTube says of a link."""
    # A watch link often carries an endless radio playlist, so only a playlist's own page counts as one.
    command = ['piano-library/.venv/bin/yt-dlp', '--no-warnings', '--no-playlist', '--flat-playlist', '-J', url]
    result = subprocess.run(['ssh', 'm1max', shlex.join(command)], capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr.strip())
    return json.loads(result.stdout)


def main(url, target, order=''):
    if Path(target).exists():
        raise SystemExit(f'{target} already exists')
    about = lookup(url)
    found = songs(about)
    if order == 'composer-first':
        for song in found:
            song['title'], song['composer'] = song['composer'], song['title']
    Path(target).write_text(json.dumps(found, ensure_ascii=False, indent=1))
    print(about['title'], '|', about.get('channel'))
    for song in found:
        length = f"{song['end'] - song['start']:.0f}s" if 'start' in song else ''
        print('  ', song['id'], '|', song['title'], '|', song['composer'], '|', length)
    print('\n' + (about.get('description') or ''))


if __name__ == '__main__':
    main(*sys.argv[1:])
