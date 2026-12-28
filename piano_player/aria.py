"""New piano music from Aria, a model trained on human performances. It runs on another Mac, over SSH.

    uv run python -m piano_player.aria jazz --output piece.mid

Aria continues music rather than starting from nothing, so it is given the opening of a library piece and only what it
adds is played. aria/generator.py is the other end, and aria/deploy.sh installs or removes it.
"""
import argparse
import json
import os
import random
import secrets
import subprocess
import threading

from .library import ROOT, RING_OUT, _finish, load_manifest, playable, write_midi

HOST = os.environ.get('ARIA_HOST', 'm1max')
COMMAND = ['ssh', '-T', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8', '-o', 'ServerAliveInterval=15', HOST,
           'cd piano-player && exec .venv/bin/python generator.py 2>generator.log']
PROMPT, LENGTH = 25, 150            # seconds given to Aria, and seconds asked of it
GENRES = ('any', 'modern', 'classical', 'jazz', 'film and tv', 'pop', 'gospel', 'bossa nova')


class Generator:
    """One connection, opened when first needed. The model stays loaded until it closes."""

    def __init__(self, command=COMMAND):
        self.command, self.process, self.lock = command, None, threading.Lock()

    def ask(self, **request):
        with self.lock:
            process = self.process
            if process is None or process.poll() is not None:
                process = self.process = subprocess.Popen(self.command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                                          stderr=subprocess.DEVNULL, text=True)
            try:
                process.stdin.write(json.dumps(request) + '\n')
                process.stdin.flush()
                reply = json.loads(process.stdout.readline())
            except (OSError, ValueError) as exc:
                self.close()
                raise RuntimeError(f'Aria could not be reached on {HOST}. Check that Mac is awake and online.') from exc
        if 'error' in reply:
            raise RuntimeError(f"Aria: {reply['error']}")
        return reply

    def close(self):
        process, self.process = self.process, None
        if process is not None:
            process.kill()
            process.wait()


def opening(piece, seconds=PROMPT):
    """The first seconds of a piece, as Aria's request wants them."""
    zero = piece['notes'][0]['start']
    ms = lambda t: max(0, round((t - zero) * 1000))
    return dict(notes=[[ms(n['start']), n['pitch'], n['velocity'], round(n['duration'] * 1000)]
                       for n in piece['notes'] if n['start'] - zero < seconds],
                pedals=[[ms(p['time']), int(p['value'] >= 64)] for p in piece['pedals'] if p['time'] - zero < seconds])


def performance(reply):
    """Aria's notes as a playable piece."""
    notes = sorted(note for note in reply['notes'] if 21 <= note[1] <= 108)     # the 88 keys
    if len(notes) < 20:
        raise RuntimeError('Aria returned almost no notes')
    sounding = 0
    for i, (start, _, _, length) in enumerate(notes):
        if start - notes[0][0] > 45000 and start - sounding > 4000:
            notes = notes[:i]       # a long silence: it finished, and began something else
            break
        sounding = max(sounding, start + length)
    zero = notes[0][0]
    # Aria knows twelve strengths of touch, ten apart. Spread them out again, so equal ones don't sound typed.
    touch = random.Random(len(notes))
    notes = [dict(start=(t - zero) / 1000, pitch=p, velocity=v + touch.randint(-4, 5), duration=d / 1000)
             for t, p, v, d in notes]
    # A key struck again while held is released first.
    held = {}
    for note in notes:
        before = held.get(note['pitch'])
        if before:
            before['duration'] = min(before['duration'], max(.01, note['start'] - before['start'] - .01))
        held[note['pitch']] = note
    last = notes[-1]['start']
    pedals = [dict(time=max(0, (t - zero) / 1000), value=127 * on) for t, on in reply['pedals']
              if (t - zero) / 1000 <= last]
    return _finish(notes, pedals)


def compose(genre='any', seed=None, *, generator, root=ROOT, seconds=LENGTH):
    seed = secrets.randbelow(2**31) if seed is None else seed
    choices = [e for e in load_manifest(root) if genre in ('any', e['genre']) and e['duration'] > PROMPT
               and not e['check']['warnings'] and e['method'] != 'composed by code']
    if not choices:
        raise RuntimeError(f'The library has no {genre} pieces to start from')
    start = random.Random(seed).choice(choices)
    reply = generator.ask(**opening(playable(start, root=root, switch_pedal=True)), seconds=seconds, seed=seed)
    piece = performance(reply)
    return dict(piece, duration=piece['duration'] + RING_OUT, seed=seed, character='Aria', blueprint='aria', tonic=0,
                title=f"After {start['title']} by {start['composer']}", composer='Aria', genre=start['genre'],
                after=start['id'], took=reply.get('took'))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('genre', nargs='?', default='any', choices=GENRES)
    parser.add_argument('--seed', type=int)
    parser.add_argument('--output', default='aria.mid')
    args = parser.parse_args()
    generator = Generator()
    piece = compose(args.genre, args.seed, generator=generator)
    generator.close()
    write_midi(piece, args.output)
    print(f"{piece['title']}, {piece['duration']:.0f} s, made in {piece['took']} s: {args.output}")


if __name__ == '__main__':
    main()
