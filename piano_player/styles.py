"""Musical profiles: pulse, subdivision, breathing and development travel together.

These are original generative grammars, not song emulators. See docs/audit/ for
reference evidence and the distinction between measurement and listening.
"""
from dataclasses import dataclass
import math

@dataclass(frozen=True)
class Style:
    name: str
    bpm: tuple[int,int]
    phrase_bars: int
    opening_pattern: str
    development_pattern: str
    apex_pattern: str
    velocity_bias: int
    melody_space: float
    rubato: float
    weights: tuple[int,...]

STYLES={
 'reverie':Style('reverie',(84,100),2,'ripple','ripple','rocking',-2,1.0,2.0,(3,3,3,2,7,0,3,3,2)),
 'spacious':Style('spacious',(44,58),4,'tolling','pendulum','broken',-5,1.5,1.5,(5,4,2,3,5,0,3,4,4)),
 'lyrical':Style('lyrical',(64,80),2,'pendulum','broken','eighths',-2,1.15,1.2,(4,4,3,2,7,0,3,3,3)),
 'flowing':Style('flowing',(80,102),2,'broken','eighths','triplets',0,1.0,.85,(3,2,4,2,9,0,3,3,2)),
 'driving':Style('driving',(108,132),2,'eighths','driving','triplets',3,.9,.55,(2,2,4,1,10,0,3,3,2)),
 'unfolding':Style('unfolding',(48,58),4,'tolling','triplets','driving',0,1.2,1.5,(5,3,4,2,11,0,3,2,3)),
}
AUTO_STYLES=('flowing','driving','spacious','lyrical','flowing','unfolding','spacious','driving','lyrical','unfolding')

def choose_style(seed, name=None):
    selected=AUTO_STYLES[seed%len(AUTO_STYLES)] if name in (None,'auto') else name
    if selected not in STYLES:
        raise ValueError(f'Unknown style {selected!r}; choose '+', '.join(STYLES))
    return STYLES[selected]


def bar_tempo(style, base_bpm, section, local, length, tension):
    progress=local/max(1,length-1)
    if style.name=='unfolding':
        # A continuous phrase-scale acceleration, not a random tempo lottery.
        endpoints={'question':(base_bpm,base_bpm+2),
            'partial_answer':(base_bpm+2,base_bpm+9),'opening_out':(base_bpm+9,base_bpm+20),
            'retreat':(base_bpm+20,base_bpm+13),'development':(base_bpm+13,base_bpm+58),
            'apex':(base_bpm+58,base_bpm+58),'release':(base_bpm+48,base_bpm+20),
            'changed_return':(base_bpm+20,base_bpm+8),'coda':(base_bpm+8,base_bpm-3)}
        lo,hi=endpoints[section]
        smooth=progress*progress*(3-2*progress)
        return lo+(hi-lo)*smooth
    push={'reverie':12,'spacious':3,'lyrical':6,'flowing':8,'driving':5}[style.name]
    ending=-4*progress if section=='coda' else 0
    return base_bpm+tension*push+ending
