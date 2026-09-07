from pathlib import Path
import argparse
import concurrent.futures
import json
import secrets
import hashlib
import sys
import tempfile
import numpy as np
import soundfile as sf
from .composition import compose
from .render import Renderer, DEFAULT_PLUGIN, DEFAULT_STATE, export_midi
from .validate import validate
from .playback import join_tail


def generate(renderer, seed, bars, directory, tonic=None):
    piece = compose(seed, bars, tonic)
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    stem = directory / f'piece-{seed}'
    stem.with_suffix('.json').write_text(json.dumps(piece, indent=2))
    export_midi(piece, stem.with_suffix('.mid'))
    provenance = renderer.render(piece, stem.with_suffix('.wav'))
    report = validate(piece, stem.with_suffix('.wav'))
    report['render'] = provenance
    musical_signature=[(n['pitch']-piece['tonic'],n['beat'],n['role']) for n in piece['notes']]
    report['score_sha256']=hashlib.sha256(json.dumps(musical_signature).encode()).hexdigest()
    stem.with_suffix('.report.json').write_text(json.dumps(report, indent=2))
    if not report['passed']:
        failed = [k for k,v in report['checks'].items() if not v]
        raise RuntimeError(f'Render failed validation: {failed}; see {stem}.report.json')
    print(f'Rendered {stem}.wav ({report["audio"]["seconds"]:.1f}s, peak {report["audio"]["peak"]:.3f})', flush=True)
    return piece, stem.with_suffix('.wav')


def setup(args):
    import pedalboard
    plugin = pedalboard.load_plugin(args.plugin,initialization_timeout=0.0)
    if Path(args.state).exists():
        plugin.raw_state = Path(args.state).read_bytes()
    print('Load your instrument (default: Kontakt NOIRE Felt), then close its window.\nThe configuration will be saved locally.',flush=True)
    plugin.show_editor()
    path = Path(args.state)
    path.parent.mkdir(parents=True,exist_ok=True)
    state = plugin.raw_state
    import mido
    probe = plugin([mido.Message('note_on',note=60,velocity=75,time=0),
                    mido.Message('note_off',note=60,time=1)],duration=3,sample_rate=44100)
    if not np.isfinite(probe).all() or float(np.sqrt(np.mean(probe**2))) < 1e-5:
        raise RuntimeError('Instrument produced no usable audio; previous saved state preserved. Load an instrument and check activation.')
    candidate = path.with_suffix(path.suffix+'.tmp')
    candidate.write_bytes(state)
    candidate.replace(path)
    print(f'Saved {path}. Run python -m piano_player render to verify audio.')


def play(renderer, args):
    if args.keep:
        return _play(renderer,args)
    with tempfile.TemporaryDirectory(prefix="piano-player-") as directory:
        args.output = directory
        return _play(renderer,args)


def _play(renderer, args):
    import sounddevice as sd
    # Render the next piece while the current one plays. Transitions overlap only
    # the released ending and next opening; no piano engine or audio time stretch.
    seed = args.seed
    piece, path = generate(renderer, seed, args.bars, args.output)
    current, sr = sf.read(path,dtype='float32',always_2d=True)
    count = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as worker, sd.OutputStream(samplerate=sr,channels=2,dtype='float32') as stream:
        while True:
            count += 1
            final = not args.forever and count >= args.pieces
            future = None
            if not final:
                seed += 1
                # Closely related minor keys share several tones across the handoff.
                next_tonic = (piece['tonic'] + (0,7,5)[count % 3]) % 12
                future = worker.submit(generate,renderer,seed,args.bars,args.output,next_tonic)
            # Keep 8s of decay available for the next opening.
            overlap = min(int(8*sr),len(current)//3)
            stop = len(current) if final else len(current)-overlap
            for offset in range(0,stop,4096):
                stream.write(current[offset:min(stop,offset+4096)])
            if final:
                break
            previous_path=path
            if not future.done():
                print('Next render missed its deadline; finishing this piece before resuming.',flush=True)
                stream.write(current[stop:])
                tail = None
            else:
                tail = current[stop:]
            try:
                piece,path = future.result(timeout=120)
            except Exception:
                if tail is not None:
                    stream.write(tail)
                raise
            following,_ = sf.read(path,dtype='float32',always_2d=True)
            if tail is not None:
                following=join_tail(tail,following)
            current=following
            if not args.keep:
                for suffix in (".wav",".json",".mid",".report.json"):
                    previous_path.with_suffix(suffix).unlink(missing_ok=True)


def main():
    parser=argparse.ArgumentParser(description='Fresh expressive piano through your own VST3 instrument.')
    parser.add_argument('command',nargs='?',choices=['play','render','verify','setup'],default='play')
    parser.add_argument('--seed',type=int,default=None)
    parser.add_argument('--bars',type=int,default=48)
    parser.add_argument('--output',default='renders')
    parser.add_argument('--plugin',default=DEFAULT_PLUGIN)
    parser.add_argument('--state',default=str(DEFAULT_STATE))
    parser.add_argument('--gain',type=float,default=4.0,help='Fixed linear output gain (default 4, +12 dB)')
    parser.add_argument('--pieces',type=int,default=1)
    parser.add_argument('--forever',action='store_true')
    parser.add_argument('--keep',action='store_true',help='Keep played pieces on disk; default playback retains only its active buffers')
    args=parser.parse_args()
    if args.seed is None: args.seed=secrets.randbelow(2**31)
    if args.pieces<1: parser.error('--pieces must be positive')
    if not np.isfinite(args.gain) or args.gain<=0: parser.error('--gain must be positive and finite')
    try:
        if args.command=='setup': return setup(args)
        print('Loading instrument…',flush=True)
        renderer=Renderer(args.plugin,args.state,gain=args.gain)
        if args.command=='play': return play(renderer,args)
        count=10 if args.command=='verify' else args.pieces
        reports=[]
        for seed in range(args.seed,args.seed+count):
            piece,path=generate(renderer,seed,args.bars,args.output)
            reports.append(json.loads(path.with_suffix('.report.json').read_text()))
        if args.command=='verify':
            hashes={r['audio']['sha256'] for r in reports}
            if len(hashes)!=count: raise RuntimeError('Repeated rendered audio detected')
            if len({r['score_sha256'] for r in reports})!=count:
                raise RuntimeError('Repeated underlying composition detected, ignoring key transposition')
            Path(args.output,'verification.json').write_text(json.dumps({'passed':True,'seeds':list(range(args.seed,args.seed+count)),'reports':reports},indent=2))
            print(f'{count} consecutive real audio renders passed.',flush=True)
    except KeyboardInterrupt:
        print('\nStopped.',file=sys.stderr)
    except Exception as exc:
        print(f'Error: {exc}',file=sys.stderr)
        raise SystemExit(1)
