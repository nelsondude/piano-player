"""Controlled, same-score acoustic probes; never used by the player."""
import copy
import json
from pathlib import Path
from piano_player.render import Renderer, export_midi
from piano_player.validate import validate


def clear_pedal(piece):
    # Re-pedal each bar; preserve the original first catch and final release.
    piece['pedals'] = [{'time':.115, 'value':127}]
    for bar in piece['bars'][1:]:
        piece['pedals'] += [{'time':round(max(0,bar['start']-.10),6),'value':0},
                            {'time':round(bar['start']+.115,6),'value':127}]
    piece['pedals'].append({'time':round(piece['duration']-.16,6),'value':0})


def thin(piece):
    groups = {}
    for n in piece['notes']:
        if n['role'].startswith('accompaniment'):
            groups.setdefault(n['bar'],set()).add(n['beat'])
    keep = {b:set(sorted(beats)[::2]) if len(beats)>4 else beats for b,beats in groups.items()}
    piece['notes'] = [n for n in piece['notes'] if
                       (not n['role'].startswith('accompaniment') or n['beat'] in keep[n['bar']])
                       and n['role'] != 'melody-harmony']


def open_voicing(piece):
    notes=piece['notes']
    for n in notes:
        if not n['role'].startswith('accompaniment') or n['pitch']>=60:
            continue
        sounding=[m for m in notes if m['role']=='motif' and m['start']<n['start']+n['duration']
                  and m['start']+m['duration']>n['start']]
        target=n['pitch']+12
        if (all(target<=m['pitch']-3 for m in sounding) and target<=71
            and not any(m is not n and m['pitch']==target and m['start']<n['start']+n['duration']
                        and m['start']+m['duration']>n['start'] for m in notes)):
            n['pitch']=target
    # Free fingers before a wide leap; pedalled resonance is unaffected.
    held=[]
    for n in notes:
        if n['role']!='bass' and not n['role'].startswith('accompaniment'):
            continue
        held=[m for m in held if m['start']+m['duration']>n['start']]
        for m in held:
            if abs(m['pitch']-n['pitch'])>16 and n['start']>m['start']+.001:
                m['duration']=max(.001,n['start']-m['start']-.001)
        held.append(n)


def main():
    source=json.loads(Path('renders/reverie-waltz/piece-2102.json').read_text())
    renderer=Renderer()
    for name,operation in [('pedal',clear_pedal),('spacing',open_voicing),('density',thin)]:
        piece=copy.deepcopy(source)
        operation(piece)
        stem=Path('renders/clarity')/name
        stem.parent.mkdir(exist_ok=True,parents=True)
        stem.with_suffix('.json').write_text(json.dumps(piece,indent=2))
        export_midi(piece,stem.with_suffix('.mid'))
        renderer.render(piece,stem.with_suffix('.wav'))
        report=validate(piece,stem.with_suffix('.wav'))
        stem.with_suffix('.report.json').write_text(json.dumps(report,indent=2))
        print(name,report['passed'],report['performance'],flush=True)
        assert report['passed']

if __name__=='__main__':main()
