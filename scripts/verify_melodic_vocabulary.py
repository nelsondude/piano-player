"""Matched owned-Noire comparisons; previous vocabulary with current form.

Captures both sides before rendering so concurrent unrelated form edits cannot
affect one side only. No installed instrument state is changed.
"""
import json
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from piano_player.composition import compose
from piano_player.patterns import realize_patterns
from piano_player.render import Renderer, export_midi
from piano_player.validate import validate
from scripts.audit_voicing import support_clashes


def main():
    dest=Path('renders/melodic-vocabulary')
    dest.mkdir(parents=True,exist_ok=True)
    jobs=[]
    for name,seed,style in (('arpeggios',11,'flowing'),('hybrid',32,'lyrical'),
                            ('chord-melody',39,'flowing'),('chromatic',5,'lyrical')):
        args=dict(style=style,meter='4/4',mode='minor')
        with patch('piano_player.arrangement.realize_arrangement',side_effect=lambda p,h,*_:realize_patterns(p,h)):
            before=compose(seed,32,**args)
        after=compose(seed,32,**args)
        assert [(b['root'],b['chord']) for b in before['bars']]==[(b['root'],b['chord']) for b in after['bars']]
        anchors=lambda p:[n for n in p['notes'] if n['role'] in ('motif','resolution')]
        assert anchors(before)==anchors(after), (name,'structural melody changed')
        jobs += [(name+'-before',before),(name+'-after',after)]
    renderer=Renderer()
    records=[]
    for name,piece in jobs:
        path=dest/f'{name}.wav'
        path.with_suffix('.json').write_text(json.dumps(piece))
        export_midi(piece,path.with_suffix('.mid'))
        render=renderer.render(piece,path)
        report=validate(piece,path)
        report['render']=render
        path.with_suffix('.report.json').write_text(json.dumps(report,indent=2))
        record=dict(name=name,path=str(path),passed=report['passed'],checks=report['checks'],
            audio=report['audio'],support_clashes=len(support_clashes(piece)),
            emitted=dict(Counter(n['melodic_gesture'] for n in piece['notes'] if 'melodic_gesture' in n)))
        records.append(record)
        (dest/'audit.json').write_text(json.dumps(records,indent=2))
        print(name,record['passed'],record['emitted'],flush=True)
        if not record['passed'] or record['support_clashes']:
            raise RuntimeError(record)
    Path('docs/audit/melodic-vocabulary-audio.json').write_text(json.dumps(records,indent=2))


if __name__=='__main__':main()
