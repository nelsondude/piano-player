"""Independent MIDI-event audit of lingering lead/support semitones."""
def support_clashes(piece):
    # Independent event simulation: note-off under sustain keeps a key sounding.
    events=[]
    for i,n in enumerate(piece['notes']):
        events.extend([(n['start'],2,i),(n['start']+n['duration'],1,i)])
    for p in piece['pedals']: events.append((p['time'],0,p['value']))
    down=False; fingers=set(); sounding={}; clashes=[]; previous=0
    for time,kind,value in sorted(events):
        if time-previous>1e-8:
            for i,a in sounding.items():
                if a['role'] not in ('motif','resolution','appoggiatura','melodic-figure'):continue
                for j,b in sounding.items():
                    optional=(b['role'].startswith(('accompaniment','flowing-pulse')) or
                              b['role'] in ('melody-harmony','inner-answer','tonal-support'))
                    if optional and abs(a['pitch']-b['pitch'])==1:
                        clashes.append((i,j,previous,time))
        if kind==0:
            down=value>=64
            if not down: sounding={i:n for i,n in sounding.items() if i in fingers}
        elif kind==1:
            fingers.discard(value)
            if not down:sounding.pop(value,None)
        else:
            fingers.add(value);sounding[value]=piece['notes'][value]
        previous=time
    durations={}
    for i,j,a,b in clashes:durations[i,j]=durations.get((i,j),0)+b-a
    return [pair for pair,d in durations.items() if d>=.12-1e-6]



def main():
    import json
    from pathlib import Path
    from unittest.mock import patch
    from piano_player.composition import compose
    from piano_player.styles import STYLES
    records=[]
    for style in STYLES:
        for form in ('developmental_arch','refrain','ground'):
            for mode in ('minor','major','dorian','mixolydian'):
                for seed,meter in ((41,'4/4'),(310,'3/4'),(2401,'12/8')):
                    args=dict(style=style,blueprint=form,mode=mode,meter=meter)
                    with patch('piano_player.voicing.protect_melody',side_effect=lambda p:p):
                        before=compose(seed,48,**args)
                    after=compose(seed,48,**args)
                    lead=lambda p:[n for n in p['notes'] if n['role'] in ('motif','resolution','appoggiatura')]
                    assert lead(before)==lead(after),(seed,args,'lead changed')
                    old,new=support_clashes(before),support_clashes(after)
                    records.append(dict(seed=seed,**args,before_clashes=len(old),after_clashes=len(new),
                                        removed_notes=len(before['notes'])-len(after['notes'])))
    report=dict(cases=len(records),before_clashes=sum(r['before_clashes'] for r in records),
                after_clashes=sum(r['after_clashes'] for r in records),
                lead_unchanged=True,records=records,
                scope='Direct one-semitone lead/optional-support overlap lasting at least 120 ms, including CC64 sustain; excludes acoustic release tails and intended melodic/ornamental intervals.')
    Path('docs/audit/voicing-comparison.json').write_text(json.dumps(report,indent=2)+'\n')
    print({k:v for k,v in report.items() if k!='records'})
    assert report['after_clashes']==0


if __name__=='__main__':main()
