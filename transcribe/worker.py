"""The M1 Max side: download recordings and turn them into MIDI at the same time.

    worker.py download      one at a time, with pauses; waits an hour if YouTube asks for a sign-in
    worker.py convert       run several; they share the work through lock files
    worker.py give | take   hand a song to another Mac, and accept its MIDI (see helper.py)

lists.json maps each song list to 'piano' (convert as it is) or 'split' (split.py handles it), in working order.
"""
import fcntl
from importlib.metadata import version
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import time

ROOT = Path.home() / 'piano-library'
RETRY = 120             # seconds before trying a refused download again; most refusals are random
AHEAD = 40              # recordings to keep waiting for the converters
CLAIM = 900             # seconds before a song given to another Mac is taken back
RESTART = 60            # songs per converter process, to keep memory in check
LOG = ROOT / 'work.log'
os.environ['PATH'] = '/opt/homebrew/bin:' + os.environ['PATH']


def log(*words):
    with open(LOG, 'a') as file:
        file.write(' '.join(map(str, (time.strftime('%H:%M'), *words))) + '\n')


def jobs(kind=None):
    """(kind, list name, song) for every song, once each, in working order."""
    seen = set()
    for name, how in json.loads((ROOT / 'lists.json').read_text()).items():
        for job in json.loads((ROOT / name).read_text()):
            if job['id'] not in seen:
                seen.add(job['id'])
                if kind in (None, how):
                    yield how, name, job


def midi(video): return ROOT / f'midi/{video}.mid'
def audio(video): return ROOT / f'audio/{video}.wav'
def bad(video): return ROOT / f'bad/{video}'
def claim(video): return ROOT / f'claims/{video}'


def made(video, part, **how):
    """Note in made.jsonl how a song's 'notes' or 'backing' came about. The last line for each counts."""
    line = json.dumps(dict(id=video, part=part, at=time.strftime('%Y-%m-%d'), **how), ensure_ascii=False)
    with open(ROOT / 'made.jsonl', 'a') as file:
        file.write(line + '\n')


def noted(video, heard, **how):
    made(video, 'notes', model='transkun ' + version('transkun'), heard=heard, **how)


def claimed(video):
    try:
        return time.time() - claim(video).stat().st_mtime < CLAIM
    except FileNotFoundError:
        return False


def finished(kind, video):
    return bad(video).exists() or (ROOT / f'meta/{video}.json' if kind == 'split' else midi(video)).exists()


def convertible(video):
    return audio(video).exists() and not midi(video).exists() and not bad(video).exists()


def lock(video):
    """An open file holding the song's lock, or None when someone else has it."""
    file = open(ROOT / f'locks/{video}', 'w')
    try:
        fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return file
    except OSError:
        file.close()


# --- Downloading ----------------------------------------------------------------------

def fetch(job):
    """Empty when the recording arrived, otherwise YouTube's complaint. Songs cut from one video share its download."""
    whole = job.get('video', job['id'])
    problem = '' if audio(whole).exists() else fetch_video(whole)
    if problem or whole == job['id']:
        return problem
    part = ROOT / f"incoming/{job['id']}.wav"
    result = subprocess.run(['ffmpeg', '-y', '-v', 'error', '-ss', str(job['start']), '-to', str(job['end']),
                             '-i', str(audio(whole)), str(part)], capture_output=True, text=True)
    if result.returncode:
        return result.stderr.strip() or 'failed'
    part.rename(audio(job['id']))
    return ''


def fetch_video(video):
    result = subprocess.run(
        [str(ROOT / '.venv/bin/yt-dlp'), '-q', '--no-warnings', '--no-playlist', '-x', '--audio-format', 'wav',
         '-o', str(ROOT / f'incoming/{video}.%(ext)s'), 'https://www.youtube.com/watch?v=' + video],
        capture_output=True, text=True)
    if result.returncode:
        return (result.stderr or result.stdout).strip() or 'failed'
    (ROOT / f'incoming/{video}.wav').rename(audio(video))
    return ''


def download():
    tries, again, recent = {}, {}, []
    gap, blocks = 6.0, 0
    while True:
        todo = [(kind, name, job) for kind, name, job in jobs() if not finished(kind, job['id'])]
        need = [t for t in todo if not audio(t[2]['id']).exists() and tries.get(t[2]['id'], 0) < 3]
        waiting = [t for t in todo if audio(t[2]['id']).exists()]
        if not need:
            (ROOT / 'downloads-done').touch()
            if not waiting:
                return log('DONE')
            time.sleep(20)
            continue
        if sum(kind != 'split' for kind, *_ in waiting) >= AHEAD:
            time.sleep(10)
            continue
        now = [t for t in need if again.get(t[2]['id'], 0) <= time.time()]
        if not now:
            time.sleep(10)
            continue
        kind, name, job = now[0]
        problem = fetch(job)
        if not problem:
            blocks = 0
            recent.append(0)
            if kind == 'split':
                log('OK downloaded', name, job['title'])
        elif any(sign in problem for sign in ('not a bot', 'cookies', '429')):
            blocks += 1
            gap = min(60, max(30, gap * 2))
            if blocks > 8:
                return log('GAVE UP: still blocked')
            log(f'BLOCKED, waiting an hour, then {gap:.0f}s pauses')
            time.sleep(3600)
            continue
        else:
            tries[job['id']] = tries.get(job['id'], 0) + 1
            again[job['id']] = time.time() + RETRY
            recent.append(1)
            log('FAIL', name, job['title'], problem[-120:].replace('\n', ' '))
        recent = recent[-20:]
        if len(recent) == 20 and sum(recent) >= 10:
            gap, recent = min(60, gap * 2), []
            log(f'many refusals, slowing to {gap:.0f}s pauses')
        time.sleep(random.uniform(gap * .7, gap * 1.3))


# --- Converting -----------------------------------------------------------------------

def convert():
    from model import Transcriber
    transcribe, count = Transcriber(), 0
    while count < RESTART:
        before = count
        for _, name, job in list(jobs('piano')):
            video = job['id']
            if count >= RESTART or not convertible(video) or claimed(video) or not (held := lock(video)):
                continue
            with held:
                if not convertible(video):
                    continue
                begun = time.time()
                try:
                    transcribe(audio(video), midi(video))
                    noted(video, 'recording')
                    log('OK', name, job['title'], f'({time.time() - begun:.0f}s)')
                except Exception as error:
                    bad(video).touch()
                    log('FAIL converting', job['title'], repr(error)[:120])
                count += 1
        if count == before:
            if (ROOT / 'downloads-done').exists():
                return
            time.sleep(5)


def give():
    """Claim the last waiting song, leave a FLAC copy in claims/ and print its id."""
    waiting = [job['id'] for _, _, job in jobs('piano') if convertible(job['id']) and not claimed(job['id'])]
    if len(waiting) < 4:        # the converters here will have these done sooner
        return print('NONE DONE' if not waiting and (ROOT / 'downloads-done').exists() else 'NONE')
    video = waiting[-1]
    held = lock(video)
    if not held:
        return print('NONE')
    with held:
        claim(video).write_text('')
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(audio(video)), str(claim(video)) + '.flac'], check=True)
    print(video)


def take(video):
    if not midi(video).exists():
        (ROOT / f'claims/{video}.mid').rename(midi(video))
        noted(video, 'recording')
    name, title = next(((name, job['title']) for _, name, job in jobs() if job['id'] == video), ('?', video))
    log('OK', name, title, '(MacBook)')
    for suffix in ('', '.flac', '.mid'):
        (ROOT / f'claims/{video}{suffix}').unlink(missing_ok=True)


if __name__ == '__main__':
    for folder in ('audio', 'midi', 'incoming', 'locks', 'bad', 'claims', 'meta'):
        (ROOT / folder).mkdir(exist_ok=True)
    dict(download=download, convert=convert, give=give, take=take)[sys.argv[1]](*sys.argv[2:])
