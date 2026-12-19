"""Find solo piano recordings for a hand-written list, where no playlist exists.

    python3 transcribe/find.py library/wanted/name.txt .local/transcribe/name.found.json

Lines are `title | composer | film or other hint`. Prints the best three for each, to be read before making a song
list: titles don't prove that a recording is solo piano. Searches run on the M1 Max. Run again to continue.
"""
from concurrent.futures import ThreadPoolExecutor
import json
from math import log10
from pathlib import Path
import re
import shlex
import subprocess
import sys
import time

from match import plain

# Signs of other instruments, lessons, long mixes and noisy live recordings.
OTHER = re.compile(
    r'\b(tutorial|synthesia|lesson|how to|karaoke|backing|accompaniment|violin|cello|guitar|flute|sax\w*|orchestra\w*|'
    r'duet|duo|trio|quartet|ft|feat|vocals?|sing\w*|cover by|live at|official video|music video|lyrics?|easy|beginner|'
    r'slow|slowed|reverb|\d* ?hours?|medley|mix|playlist|compilation|reaction|4 hands|four hands|two pianos|2 pianos|drums?|band|'
    r'full album|instrumental|left hand|sleep|relaxing|organ|music box|8 bit|lofi|remix|harp|ukulele|public|airport|'
    r'street|station|shopping|strangers?|mall)\b')


def search(title, composer, hint):
    words = f'ytsearch15:{title} {re.sub(r" [0-9]{4}$", "", hint)} {composer} solo piano'
    command = 'piano-library/.venv/bin/yt-dlp --no-warnings --flat-playlist --print ' + shlex.quote(
        '%(id)s\t%(duration)s\t%(view_count)s\t%(channel)s\t%(title)s') + ' ' + shlex.quote(words)
    result = subprocess.run(['ssh', 'm1max', command], capture_output=True, text=True)
    if 'not a bot' in result.stderr or '429' in result.stderr:
        raise SystemExit('YouTube asked for a sign-in. Wait an hour, then run this again.')
    return [line.split('\t', 4) for line in result.stdout.splitlines()]


def rank(title, composer, hits):
    wanted, found = plain(title), []
    for video, length, views, channel, name in hits:
        try:
            length, views = float(length), float(views)
        except ValueError:
            continue
        text, maker = plain(name), plain(channel)
        missing = [word for word in wanted.split() if word not in text.split()]
        if len(missing) > len(wanted.split()) // 2 or not 60 <= length <= 480 or OTHER.search(text.replace(wanted, ' ')):
            continue
        if 'pian' not in text + maker:
            continue
        score = log10(views + 1) + 1.2 * ('solo' in text.split()) + ('pian' in maker) - 2 * len(missing) \
            + .6 * (plain(composer).split()[-1] in text) + .5 * ('sheet' in text)
        found.append((round(score, 1), video, int(length), int(views), channel, name))
    return sorted(found, reverse=True)[:4]


def main(source, target):
    target = Path(target)
    songs = json.loads(target.read_text()) if target.exists() else []
    done = {(song['title'], song['composer']) for song in songs}
    wanted = [[part.strip() for part in line.split('|')] for line in Path(source).read_text().splitlines()
              if line.strip() and not line.startswith('#')]

    def look(song):
        time.sleep(1)
        return song, search(*song)

    with ThreadPoolExecutor(3) as pool:
        for (title, composer, hint), hits in pool.map(look, [song for song in wanted if tuple(song[:2]) not in done]):
            songs.append(dict(title=title, composer=composer, hint=hint, found=rank(title, composer, hits), hits=hits))
            target.write_text(json.dumps(songs, ensure_ascii=False, indent=1))
    for song in songs:
        print(f"{song['title']} ({song['hint']})")
        for _, video, length, views, channel, name in song['found'][:3]:
            print(f'    {video} {length}s {views // 1000}k {channel[:28]} | {name[:90]}')


if __name__ == '__main__':
    main(*sys.argv[1:])
