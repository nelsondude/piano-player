from pathlib import Path
import argparse
import concurrent.futures
import json
import secrets
import hashlib
import sys
import tempfile
import queue
import threading
import numpy as np
import soundfile as sf
from .composition import compose
from .customization import normalize
from .styles import STYLES
from .blueprints import BLUEPRINTS
from .session import SessionPlanner
from .render import Renderer, DEFAULT_PLUGIN, DEFAULT_STATE, export_midi, load_instrument_plugin
from .validate import validate
from .playback import join_tail


def generate(renderer, seed, bars, directory, tonic=None, style=None, coherence=.7, customization=None, meter="4/4", blueprint=None, mode=None, journey_context=None, recent_behaviors=()):
    piece = compose(seed, bars, tonic, style=style, coherence=coherence, customization=customization, meter=meter, blueprint=blueprint, mode=mode, recent_behaviors=recent_behaviors)
    if journey_context is not None:
        from .journey import prepare
        piece = prepare(piece, **journey_context)
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    stem = directory / f'piece-{seed}'
    stem.with_suffix('.json').write_text(json.dumps(piece, indent=2))
    export_midi(piece, stem.with_suffix('.mid'))
    provenance = renderer.render(piece, stem.with_suffix('.wav'))
    report = validate(piece, stem.with_suffix('.wav'))
    report['render'] = provenance
    report['blueprint'] = piece['blueprint']
    report['journey'] = piece.get('journey')
    report['tonality'] = piece.get('tonality', {'resolved': piece.get('mode', 'minor'), 'policy': 'legacy'})
    musical_signature=[(n['pitch']-piece['tonic'],n['beat'],n['role']) for n in piece['notes']]
    report['score_sha256']=hashlib.sha256(json.dumps(musical_signature).encode()).hexdigest()
    stem.with_suffix('.report.json').write_text(json.dumps(report, indent=2))
    if not report['passed']:
        failed = [k for k,v in report['checks'].items() if not v]
        raise RuntimeError(f'Render failed validation: {failed}; see {stem}.report.json')
    print(f'Rendered {stem}.wav ({report["audio"]["seconds"]:.1f}s, peak {report["audio"]["peak"]:.3f})', flush=True)
    return piece, stem.with_suffix('.wav')


def setup(args):
    plugin, _ = load_instrument_plugin(args.plugin, args.plugin_name)
    if Path(args.state).exists():
        plugin.raw_state = Path(args.state).read_bytes()
    print('Choose a patch in the instrument, then close its window.\nThe configuration will be saved locally.',flush=True)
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
    # Plugin creation/reset/render remain on the main thread (JUCE requirement).
    # The only background work is writing already-rendered PCM to one open stream.
    seed = args.seed
    journey = getattr(args, 'journey', 'shuffle') if getattr(args, 'mode', 'auto') == 'auto' else 'shuffle'
    planner = SessionPlanner(seed, bars=args.bars, style=getattr(args, "style", None), journey=journey)
    decision = planner.next_piece(0, None, None)
    coherence = getattr(args, "coherence", .7)
    customization = {key: getattr(args, key, .5) for key in ("pace", "texture", "touch", "expression")}
    customization['right_hand'] = getattr(args, 'right_hand', 'auto')
    customization['arpeggio_shape'] = getattr(args, 'arpeggio_shape', 'auto')
    customization['chord_shape'] = getattr(args, 'chord_shape', 'auto')
    previous = None
    count = 0
    piece, path = generate(renderer, seed, decision["bars"], args.output, decision["tonic"],
                           decision["style"], coherence=coherence, customization=customization, meter=getattr(args, 'meter', '4/4'), blueprint=getattr(args, 'blueprint', None), mode=decision['mode'] if journey=='smooth' else getattr(args, 'mode', 'auto'),
                           journey_context=dict(previous=previous,decision=decision['journey'],planner_seed=planner.seed,index=count) if journey=='smooth' else None,
                           recent_behaviors=decision['recent_behaviors'])
    current, sr = sf.read(path,dtype='float32',always_2d=True)
    buffers = queue.Queue(maxsize=2)
    stop_requested = threading.Event()

    def write_audio():
        with sd.OutputStream(samplerate=sr,channels=2,dtype='float32') as stream:
            while not stop_requested.is_set():
                try:
                    block = buffers.get(timeout=.1)
                except queue.Empty:
                    continue
                if block is None:
                    break
                for offset in range(0,len(block),4096):
                    if stop_requested.is_set():
                        break
                    underflow = stream.write(block[offset:offset+4096])
                    if underflow:
                        print('Audio output underrun reported by device.',file=sys.stderr,flush=True)

    worker = concurrent.futures.ThreadPoolExecutor(max_workers=1)
    playback = worker.submit(write_audio)

    def enqueue(block):
        while True:
            if playback.done():
                playback.result()
                raise RuntimeError('Audio output stopped unexpectedly')
            try:
                buffers.put(block,timeout=.1)
                return
            except queue.Full:
                continue

    try:
        count = 0
        while True:
            count += 1
            final = not args.forever and count >= args.pieces
            if final:
                enqueue(current)
                break
            previous = piece
            decision = planner.next_piece(count, piece['tonic'], decision['style'], previous=piece)
            overlap=min(int(8*sr),len(current)//3)
            if journey == 'smooth':
                from .journey import transition_gap
                gap = transition_gap(piece, decision)
                cut = min(len(current), round((piece['duration'] + gap)*sr))
                overlap = len(current)-cut
            enqueue(current[:len(current)-overlap])
            tail=current[len(current)-overlap:]
            seed += 1
            previous_path=path
            try:
                piece,path=generate(renderer,seed,decision['bars'],args.output,decision['tonic'],
                                    decision['style'],coherence=coherence, customization=customization, meter=getattr(args, 'meter', '4/4'), blueprint=getattr(args, 'blueprint', None), mode=decision['mode'] if journey=='smooth' else getattr(args, 'mode', 'auto'),
                           journey_context=dict(previous=previous,decision=decision['journey'],planner_seed=planner.seed,index=count) if journey=='smooth' else None,
                           recent_behaviors=decision['recent_behaviors'])
                following,_=sf.read(path,dtype='float32',always_2d=True)
                current=join_tail(tail,following)
            except Exception:
                # Let the complete current piece ring out before reporting failure.
                enqueue(tail)
                enqueue(None)
                playback.result()
                raise
            if not args.keep:
                for suffix in ('.wav','.json','.mid','.report.json'):
                    previous_path.with_suffix(suffix).unlink(missing_ok=True)
        enqueue(None)
        playback.result()
    finally:
        stop_requested.set()
        worker.shutdown(wait=True,cancel_futures=True)


def main():
    parser=argparse.ArgumentParser(description='Fresh expressive piano through your own VST3 instrument.')
    parser.add_argument('command',nargs='?',choices=['play','render','verify','setup'],default='play')
    parser.add_argument('--seed',type=int,default=None)
    parser.add_argument('--bars',type=int,default=None,help='Fixed form length; playback otherwise varies by character, render defaults to 48')
    parser.add_argument('--style',choices=['auto',*STYLES],default=None,help='Musical character; auto varies between pieces')
    parser.add_argument('--journey', choices=['smooth', 'shuffle'], default='smooth',
                        help='Continuous playback: related tonal journey or independent moods')
    parser.add_argument('--mode', choices=['auto', 'minor', 'major', 'dorian', 'mixolydian', 'lydian'], default='auto',
                        help='Tonal mood; auto selects a reproducible mood per piece')
    parser.add_argument('--blueprint', choices=['auto', *BLUEPRINTS], default=None,
                        help='Piece structure; omitted preserves the developmental arch; auto selects by seed')
    parser.add_argument('--meter', choices=['4/4', '3/4', '6/8', '12/8'], default='4/4')
    from .foreground import SHAPE_LABELS, CHORD_SHAPE_LABELS
    parser.add_argument('--arpeggio-shape', choices=list(SHAPE_LABELS), default='auto')
    parser.add_argument('--chord-shape', choices=list(CHORD_SHAPE_LABELS), default='auto')
    parser.add_argument('--right-hand', choices=['auto', 'melody', 'arpeggios', 'chords', 'pedal'], default='auto',
                        help='Main right-hand idea; auto chooses per piece, pedal holds a top note over moving harmony')
    for control in ('pace', 'texture', 'touch'):
        parser.add_argument('--' + control, type=float, default=.5, help=f'{control.capitalize()} from 0 to 1 (default: 0.5)')
    parser.add_argument('--expression', default=.5,
                        help='auto chooses per piece; or 0–1 (0 restrained, .5 natural, 1 expansive)')
    parser.add_argument('--coherence',type=float,default=.7,help='Motivic coherence from 0 to 1 (default: 0.7)')
    parser.add_argument('--output',default='renders')
    parser.add_argument('--plugin',default=DEFAULT_PLUGIN)
    parser.add_argument('--plugin-name',default=None,help='Component name within a multi-plugin VST3 bundle')
    parser.add_argument('--state',default=str(DEFAULT_STATE))
    parser.add_argument('--gain',type=float,default=4.0,help='Fixed linear output gain (default 4, +12 dB)')
    parser.add_argument('--pieces',type=int,default=1)
    parser.add_argument('--forever',action='store_true')
    parser.add_argument('--keep',action='store_true',help='Keep played pieces on disk; default playback retains only its active buffers')
    args=parser.parse_args()
    if args.seed is None: args.seed=secrets.randbelow(2**31)
    if args.pieces<1: parser.error('--pieces must be positive')
    customization = {key: getattr(args, key) for key in ("pace", "texture", "touch", "expression", "right_hand", "arpeggio_shape", "chord_shape")}
    try:
        if customization['expression'] != 'auto':
            customization['expression'] = float(customization['expression'])
        customization = normalize(customization)
        args.expression = customization['expression']
    except (ValueError, TypeError) as exc:
        parser.error(str(exc))
    if not np.isfinite(args.coherence) or not 0 <= args.coherence <= 1: parser.error('--coherence must be between 0 and 1')
    if not np.isfinite(args.gain) or args.gain<=0: parser.error('--gain must be positive and finite')
    try:
        if args.command=='setup': return setup(args)
        print('Loading instrument…',flush=True)
        renderer=Renderer(args.plugin,args.state,gain=args.gain,plugin_name=args.plugin_name)
        if args.command=='play': return play(renderer,args)
        count=10 if args.command=='verify' else args.pieces
        reports=[]
        for seed in range(args.seed,args.seed+count):
            piece,path=generate(renderer,seed,args.bars or 48,args.output,style=args.style,
                                coherence=args.coherence, customization=customization, meter=getattr(args, 'meter', '4/4'), blueprint=getattr(args, 'blueprint', None), mode=getattr(args, 'mode', 'auto'))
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
