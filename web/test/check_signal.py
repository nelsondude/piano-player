"""Check the browser encoder against the app: same messages, same order per key, same timing.

    PYTHONPATH=. uv run --no-sync python web/test/check_signal.py SHARD SHARDS        (SPEED=0.5 checks another speed)
"""
from collections import defaultdict
import json
import os
from pathlib import Path
import subprocess
import sys

import numpy as np

from piano_player import library
from piano_player.pianodisc import decode, message_bytes
from piano_player.render import messages

SPEED = float(os.environ.get('SPEED', 1))
here = Path(__file__).parent
node = subprocess.Popen(['node', here / 'signal.mjs', *sys.argv[1:3]], stdout=subprocess.PIPE)
entries = {e['id']: e for e in library.load_manifest()}
good = total = 0
worst = 0.0
while line := node.stdout.readline():
    head = json.loads(line)
    raw = node.stdout.read(head['size'])
    wide = raw[34] == 16
    audio = np.frombuffer(raw, '<i2' if wide else 'u1', offset=44).reshape(-1, 2)[:, 1].astype(float) - (0 if wide else 128)
    heard, wanted = defaultdict(list), defaultdict(list)
    for m in messages(library.playable(entries[head['id']], switch_pedal=True)):
        if (b := message_bytes(m)):
            wanted[b[0], b[1][0]].append((m.time / SPEED + 1.3, b[1][1]))
    for when, status, data in decode(audio):
        heard[status, data[0]].append((when, data[1]))
    heard[0xB0, 64] = heard[0xB0, 64][1:]                       # opening pedal-up
    late, same = [], set(wanted) <= set(heard)
    for key, want in wanted.items():
        got = heard[key]
        same &= [v for _, v in got[:len(want)]] == [v for _, v in want] and all(v == 0 for _, v in got[len(want):])
        late += [g[0] - w[0] for g, w in zip(got, want)]
    total += 1
    worst = max(worst, max(late) * 1000)
    if same and max(late) < .1 and min(late) > -.005:
        good += 1
    else:
        print('CHECK', head['id'], same, round(min(late) * 1000), round(max(late) * 1000), 'ms')
print(f'shard {sys.argv[1]}: {good}/{total} match, worst {worst:.0f} ms late')
