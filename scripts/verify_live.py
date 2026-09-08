"""Render real live MIDI blocks with the instrument editor open throughout."""
import argparse
import json
from pathlib import Path
import threading
import time

import numpy as np
import soundfile as sf
from piano_player.composition import compose
from piano_player.live import MidiSequence, Headroom
from piano_player.render import Renderer, DEFAULT_STATE
from piano_player.styles import STYLES
from piano_player.validate import validate


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--state', default=str(DEFAULT_STATE))
    args = parser.parse_args()
    renderer = Renderer(state=args.state)
    close = threading.Event()
    failure = []
    records = []
    directory = Path('renders/live-editor')
    directory.mkdir(parents=True, exist_ok=True)
    def render():
        try:
            # Let the main thread enter the actual native editor event loop.
            time.sleep(.5)
            headroom = Headroom(4)
            for seed in range(910, 920):
                style = list(STYLES)[seed % len(STYLES)]
                piece = compose(seed, 48, style=style)
                sequence = MidiSequence(piece, renderer.sample_rate, tail=8)
                path = directory / f'piece-{seed}.wav'
                timings = []
                with sf.SoundFile(path, 'w', samplerate=renderer.sample_rate, channels=2, subtype='FLOAT') as audio:
                    while not sequence.done:
                        started = time.perf_counter()
                        block = headroom.apply(renderer.live_block(sequence.take(2048)))
                        timings.append(time.perf_counter()-started)
                        audio.write(block)
                report = validate(piece, path)
                if not report['passed']:
                    raise RuntimeError(f'{seed}: {report["checks"]}')
                path.with_suffix('.json').write_text(json.dumps(piece, indent=2))
                path.with_suffix('.report.json').write_text(json.dumps(report, indent=2))
                records.append({'seed': seed, 'style': style, 'checks': report['checks'],
                                'performance': report['performance'], 'seconds': report['audio']['seconds'],
                                'peak': report['audio']['peak'], 'audio_sha256': report['audio']['sha256'],
                                'state_sha256': renderer.state_hash, 'effective_gain': headroom.gain,
                                'block_seconds': 2048/renderer.sample_rate,
                                'process_median_seconds': float(np.median(timings)),
                                'process_p99_seconds': float(np.percentile(timings, 99)),
                                'process_max_seconds': max(timings)})
                Path('docs/audit/live-editor-verification.json').write_text(json.dumps(records, indent=2))
                print(f'PASS live editor {seed} {style} peak={report["audio"]["peak"]:.3f}', flush=True)
            assert len({r['audio_sha256'] for r in records}) == 10
        except BaseException as exc:
            failure.append(exc)
        finally:
            close.set()
    worker = threading.Thread(target=render)
    worker.start()
    renderer.plugin.show_editor(close)
    worker.join()
    if failure:
        raise failure[0]
    print('PASS ten back-to-back real renders while editor open', flush=True)


if __name__ == '__main__':
    main()
