"""Realize related melodic endings before optional voices are arranged.

A new harmony or accompaniment does not erase memory of a melodic ending.
This owner compares final-meter melodic tails independently, preserves heads
and cadential arrivals, and chooses feasible chord-tone approaches or open
phrase destinations.
Formal literal recalls and sparse fragments retain their explicit contracts.
"""
from collections import Counter
from itertools import groupby
import random


def ending_signature(notes):
    """Relative contour of the closing gesture, independent of transposition."""
    if not notes:
        return ()
    arrival=notes[-1]['pitch']
    return tuple(n['pitch']-arrival for n in notes[-3:])


def vary_phrase_endings(piece):
    recent=[]; decisions=[]
    head_length=piece['theme']['hook_length']
    groups=[(phrase,[i for i,_ in group]) for phrase,group in
            groupby(enumerate(piece['bars']),key=lambda pair:pair[1]['phrase'])]
    for index,(phrase,ids) in enumerate(groups):
        next_ids=groups[index+1][1] if index+1<len(groups) else []
        next_notes=sorted((n for n in piece['notes'] if n['role']=='motif' and n['bar'] in next_ids),key=lambda n:n['beat'])
        next_original=ending_signature(next_notes)
        notes=sorted((n for n in piece['notes'] if n['role']=='motif' and n['bar'] in ids),key=lambda n:n['beat'])
        original=ending_signature(notes)
        remembered=Counter(signature for _,signature in recent[-4:])
        reason='fresh-ending'; technique='retain'; source=None
        if original in remembered:
            source=next(start for start,sig in reversed(recent) if sig==original)
            if any(piece['bars'][i].get('recall') for i in ids):
                reason='literal-recall'
            elif len(notes)<head_length+2:
                reason='sparse-fragment'
            else:
                arrival=notes[-1]
                last=piece['bars'][ids[-1]]
                # Closed answers and structural cadences retain their authored
                # goal. Interior open phrases can choose another chord member;
                # protecting every terminal pitch recreated the reported bug.
                open_goal=(last['section'] in ('question','opening_out','development')
                           and last['cadence']=='continue' and not last.get('crest_window'))
                targets=([(-1,'open-destination')] if open_goal else []) + [(-2,'chord-tone-approach')]
                candidates=[]
                for target_index, kind in targets:
                    target=notes[target_index]
                    pcs=piece['bars'][target['bar']]['harmonic_pitch_classes']
                    for pitch in range(max(48,target['pitch']-5),min(84,target['pitch']+5)+1):
                        if pitch==target['pitch'] or pitch%12 not in pcs:
                            continue
                        if last.get('crest_window') and pitch%12==piece['tonic']:
                            continue
                        previous=notes[target_index-1]['pitch']
                        following=arrival['pitch'] if target_index==-2 else None
                        if abs(pitch-previous)>5 or (following is not None and (abs(pitch-following)>5 or pitch==following)):
                            continue
                        if any(n is not target and n['pitch']==pitch
                               and n['role'] in ('motif','resolution','appoggiatura','suspension','suspension-resolution')
                               and n['start'] < target['start']+target['duration']
                               and n['start']+n['duration'] > target['start']
                               for n in piece['notes']):
                            continue
                        tail=[n['pitch'] for n in notes[-3:]]
                        tail[target_index]=pitch
                        signature=tuple(value-tail[-1] for value in tail)
                        if recent and signature==recent[-1][1]:
                            continue
                        # Do not turn an authored A -> B contrast into B -> B.
                        # Future material is still unmodified at this point.
                        if next_original != original and signature == next_original:
                            continue
                        candidates.append((remembered[signature], 0 if kind=='open-destination' else 1,
                                           abs(pitch-target['pitch']),pitch,target_index,kind))
                if candidates:
                    rng=random.Random(f'phrase-ending-v1:{piece["seed"]}:{ids[0]}')
                    rng.shuffle(candidates)
                    _,_,_,pitch,target_index,technique=min(candidates,key=lambda c:c[:3])
                    notes[target_index]['pitch']=pitch
                    notes[target_index]['ending_variation']=technique
                    reason='repeated-melodic-ending'
                else:
                    reason='no-compatible-approach'
        actual=ending_signature(notes)
        decisions.append(dict(phrase=phrase,start=ids[0],length=len(ids),section=piece['bars'][ids[0]]['section'],
                              source=source,technique=technique,reason=reason,
                              before=list(original),after=list(actual)))
        if notes:
            recent.append((ids[0],actual))
    piece['phrase_endings']=dict(version=1,decisions=decisions)
    piece['notes'].sort(key=lambda n:(n['start'],n['pitch'],n['role']))
    return piece
