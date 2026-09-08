"""Real Noire gate and phrase-recall listening pairs at three control settings."""
import argparse
import json
from pathlib import Path
import numpy as np
import soundfile as sf
from piano_player.cli import generate
from piano_player.render import Renderer
from piano_player.styles import STYLES


def phrase_evidence(piece):
    groups = {}
    for index, bar in enumerate(piece['bars']):
        groups.setdefault(bar['phrase'], []).append(index)
    signatures = []
    for bars in groups.values():
        notes = sorted((n for n in piece['notes'] if n['role'] == 'motif' and n['bar'] in bars),
                       key=lambda n: n['beat'])
        signature = [(int(round((n['beat'] - bars[0] * 4) * 10000)), n['pitch']) for n in notes]
        signatures.append((bars, signature))
    opening = signatures[0][1]
    exact = [bars for bars, signature in signatures[1:] if signature == opening]
    return {'opening_notes': len(opening), 'exact_phrase_returns': exact,
            'later_phrase_returns': [bars for bars in exact if bars[0] >= len(piece['bars']) * .25],
            'planned_recall_bars': sum(b['recall'] for b in piece['bars']),
            'tonic': piece['tonic'], 'final_chord': piece['bars'][-1]['chord']}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--count', type=int, default=10)
    args = parser.parse_args()
    renderer = Renderer()
    records = []
    output = Path('renders/coherence')
    audit = Path('docs/audit/coherence-verification.json')
    for coherence in (0, .7, 1):
        for style in STYLES:
            for seed in range(310, 310 + args.count):
                directory = output / str(coherence) / style
                piece, path = generate(renderer, seed, 48, directory, style=style, coherence=coherence)
                report = json.loads(path.with_suffix('.report.json').read_text())
                evidence = phrase_evidence(piece)
                if coherence >= .7 and not evidence['later_phrase_returns']:
                    raise RuntimeError(f'No full sounding phrase return: {coherence} {style} {seed}')
                records.append({'coherence': coherence, 'style': style, 'seed': seed, 'bars': 48,
                                'path': str(path), 'checks': report['checks'],
                                'seconds': report['audio']['seconds'], 'peak': report['audio']['peak'],
                                'performance': report['performance'], 'phrase_evidence': evidence,
                                'audio_sha256': report['audio']['sha256'],
                                'score_sha256': report['score_sha256'],
                                'instrument_state_sha256': report['render']['state_sha256']})
                audit.write_text(json.dumps(records, indent=2))
                if seed == 310 and evidence['later_phrase_returns']:
                    bars = evidence['later_phrase_returns'][0]
                    opening_end = next(i for i,b in enumerate(piece['bars'])
                                       if b['phrase'] != piece['bars'][0]['phrase'])
                    audio, sr = sf.read(path, dtype='float32', always_2d=True)
                    clips = []
                    for start, end in ((0, opening_end), (bars[0], bars[-1] + 1)):
                        first = piece['bars'][start]['start']
                        last = piece['bars'][end - 1]['end']
                        clip = audio[round(first*sr):round((last + .5)*sr)].copy()
                        fade = min(round(.12*sr), len(clip))
                        clip[-fade:] *= np.linspace(1, 0, fade)[:, None]
                        clips.append(clip)
                    sf.write(directory / 'opening-and-recall.wav',
                             np.concatenate((clips[0], np.zeros((round(.8*sr), 2)), clips[1])), sr)
    for coherence in (0, .7, 1):
        for style in STYLES:
            group = [r for r in records if r['style'] == style and r['coherence'] == coherence]
            assert len({r['audio_sha256'] for r in group}) == len(group)
            assert len({r['score_sha256'] for r in group}) == len(group)
    for bars in (16, 96):
        for style in STYLES:
            for seed in (310, 311):
                piece, path = generate(renderer, seed, bars, output / 'lengths' / str(bars) / style,
                                       style=style, coherence=.7)
                report = json.loads(path.with_suffix('.report.json').read_text())
                evidence = phrase_evidence(piece)
                assert evidence['later_phrase_returns'], (bars, style, seed)
                records.append({'coherence': .7, 'style': style, 'seed': seed, 'bars': bars,
                                'path': str(path), 'checks': report['checks'],
                                'seconds': report['audio']['seconds'], 'peak': report['audio']['peak'],
                                'performance': report['performance'], 'phrase_evidence': evidence,
                                'audio_sha256': report['audio']['sha256'],
                                'score_sha256': report['score_sha256'],
                                'instrument_state_sha256': report['render']['state_sha256']})
                audit.write_text(json.dumps(records, indent=2))
    print(f'{len(records)} verified real renders; unique seeds within every style/control setting.', flush=True)


if __name__ == '__main__':
    main()
