"""Find a YouTube recording for each track of a playlist, by title, artist and length.

    python3 transcribe/match.py library/playlists/name.json library/jobs/name.json

Searches run on the M1 Max. Saves as it goes, and can be run again to continue. Then add the list to library/jobs/lists.json and run deploy.sh.
"""
import json
from pathlib import Path
import re
import shlex
import subprocess
import sys
import time
import unicodedata


def plain(text):
    text = unicodedata.normalize('NFKD', text.replace("'", '').replace('’', '')).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]+', ' ', text.lower()).strip()


class Blocked(Exception):
    pass


def search(query, artist, title, seconds, used):
    """The best video: most title words found, closest length, and the artist's own upload first."""
    command = ['piano-library/.venv/bin/yt-dlp', '--no-warnings', '--flat-playlist', '--print',
               '%(id)s\t%(duration)s\t%(channel)s\t%(title)s', 'ytsearch10:' + query]
    found = subprocess.run(['ssh', 'm1max', shlex.join(command)], capture_output=True, text=True)
    if 'not a bot' in found.stderr or '429' in found.stderr:
        raise Blocked
    best, words = None, title.split()
    for line in found.stdout.splitlines():
        video, length, channel, name = line.split('\t', 3)
        try:
            off = abs(float(length) - seconds)
        except ValueError:
            continue
        hit = sum(word in plain(name).split() for word in words) / len(words) if words else float(off <= 1)
        by_artist = plain(artist) in plain(channel + ' ' + name)
        if video in used or off > 6 or hit < .6 or not (by_artist or hit == 1 and off <= 2):
            continue
        score = hit * 3 - off / 3 + ('topic' in plain(channel)) + 2 * by_artist
        if not best or score > best[0]:
            best = score, video
    return best and best[1]


def main(source, target):
    playlist, target = json.loads(Path(source).read_text()), Path(target)
    jobs = json.loads(target.read_text()) if target.exists() else []
    done, used, missing = {job['playlist_position'] for job in jobs}, {job['id'] for job in jobs}, []

    def save():
        target.write_text(json.dumps(sorted(jobs, key=lambda job: job['playlist_position']), ensure_ascii=False, indent=1))

    try:
        for position, track in enumerate(playlist['tracks'], 1):
            if position in done:
                continue
            title, artist = track['title'], track['artist'].split(',')[0]
            core = plain(re.sub(r'\(.*?\)|\[.*?\]| - .*', '', title)) or plain(title)
            video = (search(f'{artist} {title}', artist, core, track['seconds'], used)
                     or search(f"{title} {artist} {track['album'] or ''} topic", artist, core, track['seconds'], used))
            if video:
                used.add(video)
                jobs.append(dict(id=video, title=title, composer=track['artist'], performer=track['artist'], album=track['album'],
                                 playlist=playlist['name'], playlist_position=position))
                save()
            else:
                missing.append(f'{title} - {artist}')
            time.sleep(.5)
    except Blocked:
        print('YouTube asked for a sign-in. Wait an hour, then run this again.')
    print(len(jobs), 'of', len(playlist['tracks']), 'found. Missing:', *missing, sep='\n  ')


if __name__ == '__main__':
    main(*sys.argv[1:])
