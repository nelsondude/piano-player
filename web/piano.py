"""Build the virtual piano's sample packs. Needed once; the results are not in Git.

    uv run --no-sync python web/piano.py [piano|rhodes]        (from the repository root; both without a name)

piano: Salamander Grand Piano V3 by Alexander Holm, a Yamaha C5, CC BY 3.0. This takes 8 of its 16 velocity layers from the
48 kHz/24-bit recordings, starts each sample at its attack (the offsets and tuning are Markus Fiedler's and kinwie's, from
the SFZ version), and stores the samples of a key together in one file: public/piano/<key>.bin. index.json says what is where.

rhodes: jRhodes3d by Jeff Learman, a 1977 Rhodes Mark I Stage 73, CC BY 4.0. https://github.com/sfzinstruments/jlearman.jRhodes3d
The stereo version, with up to 5 velocity layers on every fourth white key, in public/rhodes.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request

import numpy as np

HERE = Path(__file__).resolve().parent
GITHUB = 'https://raw.githubusercontent.com/sfzinstruments/'
SOURCE = GITHUB + 'SalamanderGrandPiano/3382bf9496bba2486f5ab0de55a264d1dfc38404/'
STORE = HERE / '.salamander'                    # the original recordings, about 330 MB
RHODES = GITHUB + 'jlearman.jRhodes3d/4508215a0ec6613a2af19d6f4dc7b329e0e7bba0/'
RATE = 44100
LAYERS = {1: 18, 4: 40, 6: 48, 8: 60, 10: 76, 12: 92, 14: 108, 16: 124}        # recorded layer: the velocity it is
KEYS = range(21, 109, 3)
NAMES = 'C C# D D# E F F# G G# A A# B'.split()
LEAD = 0.003                                    # seconds kept before the attack


def fetch(name, source=SOURCE, store=STORE):
    path = store / name
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(source + urllib.parse.quote(name), timeout=60) as reply:
            data = reply.read()
        path.with_suffix('.part').write_bytes(data)
        path.with_suffix('.part').replace(path)
    return path


def table(name, prefix):
    text = fetch(f'Data/{name}.txt').read_text()
    return [int(value) for _, value in sorted(re.findall(rf'#define \${prefix}(\d+) (-?\d+)', text))]


def sample(name, start=0.0, longest=30.0):
    return encode(fetch(f'Samples/{name}.flac'), start, longest)


def attack(path):
    """Seconds until the sound begins."""
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-t', '1', '-ar', str(RATE), '-ac', '1', '-f', 'f32le', '-'],
                         check=True, capture_output=True).stdout
    sound = np.abs(np.frombuffer(raw, '<f4'))
    return float(np.argmax(sound > sound.max() * .05)) / RATE


def encode(path, start, longest, rate='160k'):
    """Encode one recording. Returns its AAC and how loud it was: `gain` undoes the levelling done here."""
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ss', f'{max(0, start - LEAD):.6f}', '-t', str(longest), '-ar', str(RATE),
                          '-ac', '2', '-f', 'f32le', '-'], check=True, capture_output=True).stdout
    sound = np.frombuffer(raw, '<f4').reshape(-1, 2).copy()
    fade = min(len(sound) // 4, 2 * RATE)
    sound[-fade:] *= np.cos(np.linspace(0, np.pi / 2, fade))[:, None] ** 2
    sound[:44] *= np.linspace(0, 1, 44)[:, None]
    peak = float(np.abs(sound).max())
    body = sound[:int(.4 * RATE)]
    level = 10 * np.log10(float((body ** 2).mean()) + 1e-12)
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder) / 'sample.m4a'
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'f32le', '-ar', str(RATE), '-ac', '2', '-i', '-', '-c:a', 'aac_at',
                        '-b:a', rate, '-map_metadata', '-1', '-movflags', '+faststart', out],
                       input=(sound * (.7 / peak)).tobytes(), check=True)
        return dict(data=out.read_bytes(), gain=round(peak / .7, 6), level=round(level, 2), seconds=round(len(sound) / RATE, 3))


def grand():
    tune = table('tune_ret', 'TUNE')
    offsets = {layer: table(f'vel_{layer:02}', 'OFF') for layer in LAYERS}

    def key(number):
        midi = KEYS[number]
        name = f'{NAMES[midi % 12]}{midi // 12 - 1}'
        longest = float(np.interp(midi, [21, 45, 60, 84, 108], [15, 13, 10, 5, 2.5]))      # high strings die away sooner
        parts = [dict(sample(f'{name}v{layer}', offsets[layer][number] / 48000, longest), velocity=velocity)
                 for layer, velocity in LAYERS.items()]
        if midi <= 87:                          # strings that ring on as the damper falls
            parts.append(dict(sample(f'harmL{name}', longest=5), kind='ring'))
        parts.append(dict(sample(f'rel{midi - 20}', longest=1), kind='release'))
        return midi, tune[number], parts

    with ThreadPoolExecutor(8) as pool:
        keys = list(pool.map(key, range(len(KEYS))))
    # Some keys were recorded louder than their neighbours. Go halfway to the average of the five around each.
    for layer in range(len(LAYERS)):
        levels = np.pad([parts[layer]['level'] for _, _, parts in keys], 2, mode='edge')
        for n, (_, _, parts) in enumerate(keys):
            change = (levels[n:n + 5].mean() - levels[n + 2]) / 2 if 2 <= n < len(keys) - 2 else 0
            parts[layer]['gain'] = round(parts[layer]['gain'] * 10 ** (change / 20), 6)
            parts[layer]['level'] = round(parts[layer]['level'] + change, 2)
    pedal = [dict(sample(f'pedal{way}{n}', longest=2.5), kind=kind) for way, kind in (('D', 'down'), ('U', 'up')) for n in (1, 2)]
    write('piano', [*keys, ('pedal', 0, pedal)], dampers=88)


def rhodes():
    keys = [(29, 'F1'), (35, 'B1'), (40, 'E2'), (45, 'A2'), (50, 'D3'), (55, 'G3'), (59, 'B3'), (62, 'D4'), (65, 'F4'), (71, 'B4'),
            (76, 'E5'), (81, 'A5'), (86, 'D6'), (91, 'G6'), (96, 'C7')]
    strengths = {5: 34, 4: 60, 3: 84, 2: 104, 1: 120}       # recorded layer: the velocity it is, from its SFZ mapping
    without = {71: [3], 76: [3], 81: [3, 1], 86: [3, 1], 91: [3, 1], 96: [3, 1]}           # high notes have fewer layers

    def key(item):
        midi, name = item
        longest = float(np.interp(midi, [29, 50, 71, 96], [14, 12, 8, 4]))
        parts = []
        for layer, velocity in strengths.items():
            if layer in without.get(midi, []):
                continue
            path = fetch(f'jRhodes3d-st/A_{midi:03}__{name}_{layer}-ST.flac', RHODES, HERE / '.rhodes')
            parts.append(dict(encode(path, attack(path), longest, '128k'), velocity=velocity))
        return midi, 0, parts

    with ThreadPoolExecutor(8) as pool:
        packed = list(pool.map(key, keys))
    # These recordings are all about equally loud, for the player to add the dynamics. So each gets the loudness of its
    # velocity here: about as the grand piano has it, and in whole songs as loud as that
    # (notes ring on longer, so each is a little softer).
    medium = {midi: next(p['level'] for p in parts if p['velocity'] == 60) for midi, _, parts in packed}
    middle = np.mean([level for midi, level in medium.items() if 50 <= midi <= 76])
    for midi, _, parts in packed:
        for part in parts:
            aim = medium[midi] - middle - 23.5 + 24 * np.log10(part['velocity'] / 60)
            part['gain'] = round(float(part['gain'] * 10 ** ((aim - part['level']) / 20)), 6)
            part['level'] = round(float(aim), 2)
    write('rhodes', packed, dampers=127)


def write(folder, keys, dampers):
    """dampers: the highest key that has one."""
    out = HERE / 'public' / folder
    out.mkdir(parents=True, exist_ok=True)
    index, total = {}, 0
    for name, cents, parts in keys:
        body = b''.join(p['data'] for p in parts)
        (out / f'{name}.bin').write_bytes(body)
        total += len(body)
        index[name] = dict(v=hashlib.sha256(body).hexdigest()[:8], bytes=len(body), tune=cents,
                           parts=[{**{k: v for k, v in p.items() if k != 'data'}, 'size': len(p['data'])} for p in parts])
    (out / 'index.json').write_text(json.dumps(dict(bytes=total, dampers=dampers, files=index), separators=(',', ':')))
    print(f'{folder}: {len(index)} files, {total / 1e6:.1f} MB')


if __name__ == '__main__':
    for name in sys.argv[1:] or ['piano', 'rhodes']:
        dict(piano=grand, rhodes=rhodes)[name]()
