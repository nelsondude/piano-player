"""Measure real preparation and Play latency through the desktop protocol.

Plays briefly at low volume on the current system output. No UI is required.
uv run python -m scripts.desktop_probe
"""
import json
import queue
from pathlib import Path
import subprocess
import sys
import threading
import time


def main():
    output = Path('.local/desktop-probe.json')
    output.parent.mkdir(exist_ok=True)
    child = subprocess.Popen([sys.executable, '-u', '-m', 'piano_player.desktop'],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, text=True, bufsize=1)
    lines = queue.Queue()
    def read():
        for line in child.stdout:
            if line.startswith('PLAYER_EVENT '):
                lines.put(json.loads(line[13:]))
        lines.put({'state': 'exited'})
    threading.Thread(target=read, daemon=True).start()
    def send(**command):
        child.stdin.write(json.dumps(command) + '\n')
        child.stdin.flush()
    def wait(predicate):
        deadline = time.monotonic() + 60
        while True:
            event = lines.get(timeout=max(.01, deadline - time.monotonic()))
            if event['state'] in ('error', 'exited'):
                raise RuntimeError(event)
            if predicate(event):
                return event
    try:
        wait(lambda e: e['state'] == 'idle')
        send(command='volume', value=.08)
        started = time.perf_counter()
        send(command='prepare', style='driving')
        wait(lambda e: e.get('ready') is True)
        prepared = time.perf_counter() - started
        started = time.perf_counter()
        send(command='play', style='driving')
        playing = wait(lambda e: e['state'] == 'playing')
        latency = time.perf_counter() - started
        started = time.perf_counter()
        send(command='stop')
        wait(lambda e: e['state'] == 'idle')
        result = {'preparation_seconds': prepared, 'prepared_play_seconds': latency,
                  'stop_to_idle_seconds': time.perf_counter() - started,
                  'playing': playing}
        output.write_text(json.dumps(result, indent=2))
        print(json.dumps(result, indent=2))
    finally:
        if child.poll() is None:
            send(command='quit')
            try:
                child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()


if __name__ == '__main__':
    main()
