"""On the MacBook: fetch waiting songs from the M1 Max, convert them here and send the MIDI back.

Everything is downloaded by the M1 Max. Stopping this at any time is safe: a claimed song is taken back after 15 minutes.
"""
from pathlib import Path
import queue
import subprocess
import threading
import time

HOST, REMOTE = 'm1max', 'piano-library/claims'
HERE = Path(__file__).resolve().parents[1] / '.local/transcribe/helper'


def worker(*command):
    return subprocess.run(['ssh', '-o', 'ConnectTimeout=20', HOST, 'cd piano-library; PATH=/opt/homebrew/bin:$PATH '
                           '.venv/bin/python worker.py ' + ' '.join(command)], capture_output=True, text=True).stdout.split('\n')


def fetch(songs):
    """Keep one song ready, so the model never waits for a copy."""
    while True:
        video = next((line for line in reversed(worker('give')) if line), 'NONE')
        if video == 'NONE DONE':
            return songs.put(None)
        if video == 'NONE':
            time.sleep(30)
        elif not subprocess.run(['scp', '-q', f'{HOST}:{REMOTE}/{video}.flac', HERE / f'{video}.flac']).returncode:
            songs.put(video)


def main():
    from model import Transcriber
    HERE.mkdir(parents=True, exist_ok=True)
    songs = queue.Queue(1)
    threading.Thread(target=fetch, args=(songs,), daemon=True).start()
    transcribe = Transcriber()
    while (video := songs.get()):
        begun, flac, midi = time.time(), HERE / f'{video}.flac', HERE / f'{video}.mid'
        try:
            transcribe(flac, midi)
            subprocess.run(['scp', '-q', midi, f'{HOST}:{REMOTE}/{video}.mid'], check=True)
            worker('take', video)
            print(time.strftime('%H:%M'), video, f'{time.time() - begun:.0f}s', flush=True)
        except Exception as error:
            print('FAIL', video, repr(error)[:200], flush=True)
        for file in (flac, midi):
            file.unlink(missing_ok=True)


if __name__ == '__main__':
    main()
