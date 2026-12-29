"""On the M1 Max, for lists marked 'split': separate the piano, convert it, and keep everything else as accompaniment."""
from functools import cache
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

from worker import ROOT, audio, bad, jobs, made, midi, noted

SEPARATOR = Path.home() / '.local/share/uv/tools/audio-separator/bin/audio-separator'
MODEL, MODELS = 'BS-Rofo-SW-Fixed.ckpt', Path.home() / 'models/uvr-flat'
VOICE = 'becruily_deux.ckpt', '--mdxc_overlap', 8, '--use_soundfile'     # for a singer and a piano. The listener prefers overlap 8
BOTH = *VOICE, 'then', MODEL                                             # for a singer with a band: the voice first, then the rest
LOUD, LIMIT, BITS = -18, .8, '160k'       # of a backing track: LUFS, peak and AAC bit rate
RATE = 22050
os.environ['PYTORCH_ENABLE_MPS_FALLBACK'] = '1'


def log(*words):
    print(time.strftime('%H:%M'), *words, flush=True)


def run(*command, errors=False):
    result = subprocess.run([str(part) for part in command], capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError((result.stderr or result.stdout).strip()[-200:])
    return result.stderr if errors else result.stdout


@cache
def separator():
    return run(SEPARATOR, '--version').strip()


def separation(model):
    """How the stems were made, for made.jsonl: the model with its settings, and the program."""
    return dict(separated=' '.join(map(str, model)), separator=separator())


def loudness(path):
    """Mean power in half-second steps."""
    import numpy as np
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-ac', '1', '-ar', str(RATE), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    samples, step = np.frombuffer(raw, '<f4'), RATE // 2
    return (samples[:len(samples) // step * step].reshape(-1, step).astype(float) ** 2).mean(1)


def extract(source, folder, model):
    """{name: file} of what one model finds."""
    shutil.rmtree(folder, ignore_errors=True)
    run(SEPARATOR, source, '--model_filename', *model, '--model_file_dir', MODELS, '--output_dir', folder, '--output_format', 'FLAC')
    stems = {re.search(r'\((\w+)\)', path.name)[1].lower(): path for path in folder.glob('*.flac')}
    if 'instrumental' in stems:         # what is left without the voice is the piano
        stems['piano'] = stems.pop('instrumental')
    return stems


def separate(source, folder, model=(MODEL,)):
    """The stems, each one's share of the sound, how often others are heard, and how often the piano is."""
    if model == BOTH:
        voice = extract(source, folder, VOICE)
        rest = voice['piano'].rename(folder / 'rest.flac')      # stems are known by the brackets in their names
        stems = extract(rest, folder / 'rest', (MODEL,))
        stems['leftover'] = stems.pop('vocals')                 # what the first model missed stays in the backing
        stems['vocals'] = voice['vocals']
    else:
        stems = extract(source, folder, model)
    power = {name: loudness(path) for name, path in stems.items()}
    total = sum(power.values())
    share = {name: round(float(p.sum() / total.sum()), 4) for name, p in power.items()}
    loud = total > total.mean() * .05
    others = float((((total - power['piano']) / (total + 1e-12))[loud] > .1).mean())
    piano = float((power['piano'][loud] / (total[loud] + 1e-12) > .05).mean())
    return stems, share, others, piano


def sample(source, length, target):
    """Six 5-second cuts from start to end, which settle most songs."""
    cuts = [part for at in (.02, .2, .37, .54, .71, .88) for part in ('-ss', length * at, '-t', 5, '-i', source)]
    run('ffmpeg', '-y', '-v', 'error', *cuts, '-filter_complex', 'concat=n=6:v=0:a=1', target)


def mixed(paths, end):
    """ffmpeg arguments that add files up in stereo and then apply `end`."""
    return [*(x for path in paths for x in ('-i', path)), '-filter_complex',
            f'amix=inputs={len(paths)}:normalize=0,aformat=channel_layouts=stereo,{end}']


def save(paths, gain, target):
    part = target.with_suffix('.part.m4a')
    run('ffmpeg', '-y', '-v', 'error', *mixed(paths, f'volume={gain:.2f}dB,alimiter=limit={LIMIT}:level=0:latency=1,aresample=44100'),
        '-c:a', 'aac_at', '-b:a', BITS, '-movflags', '+faststart', part)
    part.rename(target)


def accompany(stems, target):
    """Everything but the piano, in stereo as recorded, at one loudness. One gain for the whole song, so its dynamics stay.
    The voice and the band are also saved apart, at the same gain, when the voice was taken first and there is a band."""
    others = {name: path for name, path in stems.items() if name != 'piano'}
    heard = run('ffmpeg', '-hide_banner', '-nostats', *mixed(others.values(), 'ebur128'), '-f', 'null', '-', errors=True)
    gain = LOUD - float(re.findall(r'I:\s+(-?[\d.]+) LUFS', heard)[-1])
    save(others.values(), gain, target)
    voice = [path for name, path in others.items() if name in ('vocals', 'leftover')]
    band = [path for path in others.values() if path not in voice]
    if 'leftover' in others:
        (ROOT / 'apart').mkdir(exist_ok=True)
        save(voice, gain, ROOT / f'apart/{target.stem}.voice.m4a')
        save(band, gain, ROOT / f'apart/{target.stem}.band.m4a')
    return f'{LOUD} LUFS, limit {LIMIT}, stereo AAC {BITS}'


def audible(path):
    """Whether small speakers have anything to play: rumble below 250 Hz is not a backing track."""
    heard = run('ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af',
                'highpass=f=250:p=2,highpass=f=250:p=2,volumedetect', '-f', 'null', '-', errors=True)
    return float(re.search(r'mean_volume: (-?[\d.]+|-inf) dB', heard)[1]) > -45


def voice_and_piano(share):
    """Whether six stems found a singer, and next to nothing else besides the piano."""
    return share['vocals'] > .05 and share['piano'] + share['vocals'] > .95


def process(job):
    video = job['id']
    source, folder = audio(video), ROOT / f'stems/{video}-song'       # not the folder of `widen`, which may run meanwhile
    length = float(run('ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', source))
    only_piano = duet = False
    sampled = None
    if job.get('solo'):                 # known to be piano alone, whatever the stems say
        only_piano, share, others, piano = True, {'piano': 1.0}, 0.0, 1.0
    elif length > 90:
        clip = ROOT / f'stems/{video}-sample.wav'
        sample(source, length, clip)
        stems, share, others, piano = separate(clip, folder)
        clip.unlink()
        only_piano = share['piano'] > .99 and others < .03
        duet, sampled = voice_and_piano(share), share
    model = VOICE if duet else BOTH if sampled and sampled['vocals'] > .05 or job.get('voice') else (MODEL,)
    if not only_piano:
        stems, share, others, piano = separate(source, folder, model)
    if share['piano'] > .95 and not duet:            # traces of others are mostly the piano itself, and cost it notes
        kind = 'solo'
    elif share['piano'] < .03 and piano < .15:
        kind = 'no piano'
    else:
        kind = 'with accompaniment'
    if kind == 'with accompaniment' and job.get('backing', True):
        level = accompany(stems, ROOT / f'accomp/{video}.m4a')
        if audible(ROOT / f'accomp/{video}.m4a'):
            made(video, 'backing', **separation(model), level=level)
        else:
            (ROOT / f'accomp/{video}.m4a').unlink()
            kind = 'solo'
    if kind == 'with accompaniment' or kind == 'solo' and not midi(video).exists():
        part = ROOT / f'midi/{video}.part.mid'
        run(ROOT / '.venv/bin/transkun', source if kind == 'solo' else stems['piano'], part, '--device', 'mps')
        part.rename(midi(video))
        noted(video, 'recording') if kind == 'solo' else noted(video, 'piano stem', **separation(model))
    (ROOT / f'meta/{video}.json').write_text(json.dumps(
        dict(kind=kind, energy=share, sampled=sampled, often=round(others, 3), piano_heard=round(piano, 3))))
    shutil.rmtree(folder, ignore_errors=True)
    log('OK', kind, job['title'], share['piano'], round(piano, 2))


def channels(path):
    return int(run('ffprobe', '-v', 'error', '-show_entries', 'stream=channels', '-of', 'csv=p=0', path).strip().strip(','))


def widen(only=()):
    """Make the mono backing tracks of before again, in stereo, or the named ones whatever they are. The notes stay.
    Can be stopped and started at any time."""
    for old in sorted((ROOT / 'accomp').glob('*.m4a')):
        video = old.stem
        if video.endswith('.part') or (video not in only if only else channels(old) == 2):
            continue
        try:
            about = json.loads((ROOT / f'meta/{video}.json').read_text())
            sampled = about.get('sampled')
            duet = bool(sampled) and voice_and_piano(sampled)
            model = BOTH if 'leftover' in about['energy'] else VOICE if duet else (MODEL,)
            stems, *_ = separate(audio(video), ROOT / f'stems/{video}', model)
            made(video, 'backing', level=accompany(stems, old), **separation(model))
            log('OK stereo', video)
        except Exception as error:
            log('FAIL stereo', video, str(error).replace('\n', ' ')[-160:])
        shutil.rmtree(ROOT / f'stems/{video}', ignore_errors=True)


def main():
    for folder in ('accomp', 'meta', 'stems', 'bad'):
        (ROOT / folder).mkdir(exist_ok=True)
    failed = set()
    while True:
        waiting = [job for _, _, job in jobs('split') if audio(job['id']).exists() and not bad(job['id']).exists()
                   and not (ROOT / f"meta/{job['id']}.json").exists()]
        for job in waiting[:1]:                 # then look again, so a list put first really is next
            try:
                process(job)
            except Exception as error:
                if job['id'] in failed:
                    bad(job['id']).touch()      # twice is enough
                failed.add(job['id'])
                log('FAIL', job['title'], str(error).replace('\n', ' ')[-160:])
        if not waiting:
            if (ROOT / 'downloads-done').exists():
                return
            time.sleep(60)


if __name__ == '__main__':
    widen(sys.argv[2:]) if sys.argv[1:2] == ['widen'] else main()
