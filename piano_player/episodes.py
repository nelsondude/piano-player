"""Finite episode arcs shared by form allocation and harmonic planning.

These bounds describe this generator's mobile episodes, not universal rules of
music. Longer requested forms add another refrain/episode, rather than restart
an episode whose musical thought has already ended.
"""
from dataclasses import dataclass

MAX_EPISODE_BARS = 24

@dataclass(frozen=True)
class EpisodeArc:
    roles: tuple[str, ...]
    bars: int


def episode_arc(bars: int) -> EpisodeArc:
    if not 1 <= bars <= MAX_EPISODE_BARS:
        raise ValueError('episode duration must fit one complete bounded arc')
    full, tail = divmod(bars,4)
    # Statement/restatement, then increasing motion and a single ending.
    # Short forms may combine presentation and preparation in one unit.
    roles = {
        0: (),
        1: ('prepare',),
        2: ('departure','prepare'),
        3: ('departure','continuation','prepare'),
        4: ('departure','departure','continuation','prepare'),
        5: ('departure','departure','continuation','arrival','prepare'),
        6: ('departure','departure','continuation','continuation','arrival','prepare'),
    }[full]
    if tail:
        # A compact partial unit is the ending, not a new statement.
        roles = roles[:-1] + (('departure' if len(roles) == 1 else 'continuation'),) if roles else roles
        roles += ('prepare',)
    return EpisodeArc(roles,bars)


def episode_label(index: int) -> str:
    """B, C, ... Z, AA ... for arbitrary explicitly requested long forms."""
    value=index+2
    label=''
    while value:
        value,remainder=divmod(value-1,26)
        label=chr(97+remainder)+label
    return 'episode-'+label
