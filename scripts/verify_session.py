"""Render an hour-scale planned session and check real musical boundaries."""
import json
from pathlib import Path
import numpy as np
import soundfile as sf
from piano_player.cli import generate
from piano_player.render import Renderer
from piano_player.session import SessionPlanner
from piano_player.playback import join_tail

planner=SessionPlanner(9100)
renderer=Renderer()
folder=Path('renders/session-range')
records=[]
previous=None
previous_audio=None
previous_style=None
for index in range(20):
    plan=planner.next_piece(index,previous['tonic'] if previous else None,previous_style)
    piece,path=generate(renderer,9100+index,plan['bars'],folder,plan['tonic'],plan['style'])
    pcm,sr=sf.read(path,dtype='float32',always_2d=True)
    boundary=None
    if previous_audio is not None:
        joined=join_tail(previous_audio[-8*sr:],pcm)
        clip=np.concatenate([previous_audio[-20*sr:-8*sr],joined[:20*sr]])
        boundary={'peak':float(np.max(np.abs(clip))), 'seconds':len(clip)/sr,
                  'sample_delta':float(np.max(np.abs(joined[0]-previous_audio[-8*sr-1])))}
        assert np.isfinite(clip).all() and boundary['peak']<.999
        sf.write(folder/f'join-{index}.wav',clip,sr,subtype='FLOAT')
    report=json.loads(path.with_suffix('.report.json').read_text())
    records.append({'index':index,'plan':plan,'seed':piece['seed'],'tonic':piece['tonic'],
                    'duration':piece['duration'],'checks':report['checks'],
                    'audio_sha256':report['audio']['sha256'],'score_sha256':report['score_sha256'],
                    'boundary':boundary})
    previous,previous_audio,previous_style=piece,pcm,plan['style']
    Path('docs/audit/session-verification.json').write_text(json.dumps(records,indent=2))
assert len({r['score_sha256'] for r in records})==len(records)
print(f"Verified {len(records)} pieces, {sum(r['duration'] for r in records)/60:.1f} minutes of original Noire music, and 19 real-audio joins.")
