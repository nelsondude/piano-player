"""Immutable phrase arrangement: one owner for gesture and hand coordination.

Consumes the resolved form/harmony and accompaniment palette. No pitches or
performance timestamps are generated here; realizers consume this contract.
"""
from dataclasses import asdict, dataclass
from itertools import groupby
import random
from .patterns import plan_patterns
from .ideas import effective_recall
from .role_policy import is_mobile, is_protected_bar


@dataclass(frozen=True)
class Gesture:
    family: str
    contour: tuple[int, ...] = ()
    chord_voices: int = 0
    chromatic: bool = False


GESTURES = {
    'rising-arpeggio': Gesture('arpeggio', (0, 1, 2)),
    'falling-arpeggio': Gesture('arpeggio', (2, 1, 0)),
    'turning-arpeggio': Gesture('arpeggio', (0, 1, 2, 1)),
    'upper-rock': Gesture('broken-chord', (1, 2, 1, 0)),
    'paired-voices': Gesture('voiced-melody', chord_voices=1),
    'chord-melody': Gesture('voiced-melody', chord_voices=2),
    'chord-unfolding': Gesture('hybrid', (0, 1, 2), 1),
    'arpeggio-to-chord': Gesture('hybrid', (2, 1, 0), 1),
    'chromatic-approach': Gesture('approach', chromatic=True),
}
HOME = {
    'spacious': ('paired-voices', 'chord-melody', 'chord-unfolding'),
    'lyrical': ('paired-voices', 'arpeggio-to-chord', 'chromatic-approach'),
    'unfolding': ('chord-unfolding', 'rising-arpeggio', 'paired-voices'),
    'flowing': ('rising-arpeggio', 'falling-arpeggio', 'turning-arpeggio', 'upper-rock'),
    'driving': ('upper-rock', 'chord-unfolding', 'arpeggio-to-chord'),
    'reverie': ('turning-arpeggio', 'paired-voices', 'chromatic-approach'),
}


@dataclass(frozen=True)
class PhraseArrangement:
    start: int
    length: int
    phrase: str
    gesture: str | None
    moving_hand: str
    reason: str
    left_activity: str
    countermelody: bool = False


@dataclass(frozen=True)
class ArrangementPlan:
    phrases: tuple[PhraseArrangement, ...]
    bar_phrases: tuple[int, ...]
    accompaniment: tuple[str | None, ...]
    home: str
    moving: str
    accompaniment_palette: tuple[tuple[str, str | int], ...]
    version: int = 1
    foreground_family: str = 'melody'

    def for_bar(self, bar):
        return self.phrases[self.bar_phrases[bar]]

    def metadata(self):
        return dict(version=self.version, home=self.home, moving=self.moving,
                    foreground_family=self.foreground_family,
                    accompaniment_palette=[list(pair) for pair in self.accompaniment_palette],
                    phrases=[asdict(phrase) for phrase in self.phrases],
                    bar_phrases=list(self.bar_phrases), accompaniment=list(self.accompaniment))


def plan_arrangement(form, harmonic_plan, *, seed, style, meter, right_hand='melody'):
    """Resolve exact phrase coverage and complementary hand roles once.

    A returns recover home; mobile episodes contrast it. If any bar of a
    phrase is a protected arrival, the whole phrase keeps its original voice.
    Harmonic progression and motif anchors remain owned by their planners.
    """
    if len(form) != len(harmonic_plan.chords):
        raise ValueError('Arrangement requires complete resolved harmony')
    form = [dict(item) for item in form]
    accompaniment_palette = plan_patterns(form, seed, style, meter)
    rng = random.Random(f'melodic-vocabulary-v1:{seed}:{style}')
    home = rng.choice(HOME[style])
    moving = rng.choice(tuple(g for g in GESTURES if GESTURES[g].family != GESTURES[home].family))
    phrases, mapping = [], []
    for _, grouped in groupby(enumerate(form), key=lambda pair: pair[1]['phrase']):
        entries = list(grouped)
        start, first = entries[0]
        protected = any(is_protected_bar(
                            item['section'], local=item['local'], length=item['length'],
                            local_arrival=item.get('local_arrival', False),
                            crest_window=item.get('crest_window', False))
                        for _, item in entries)
        gesture = None if protected else moving if is_mobile(first['section']) else home
        recalled = effective_recall(first, first['phrase'] in harmonic_plan.recalls)
        if recalled and not protected:
            gesture = home
        if first['section'] == 'release' and first.get('crest_window') and phrases:
            gesture = phrases[-1].gesture
        counter = (not protected and len(entries) >= 2 and start > 1
                   and first['section'] in ('opening_out', 'development')
                   and first.get('variation_axis') not in ('harmony', 'register')
                   and random.Random(f'counter-entry-v1:{seed}:{start}').random() < .55)
        if right_hand != 'melody':
            gesture = None
            counter = False
        if counter:
            gesture = None
        hand = 'right' if right_hand == 'arpeggios' or counter or (gesture and GESTURES[gesture].contour) else 'left'
        phrases.append(PhraseArrangement(start, len(entries), first['phrase'], gesture, hand,
            'foreground-'+right_hand if right_hand != 'melody' else
            'delayed-countermelody' if counter else 'protected-arrival' if protected else 'episode-contrast' if gesture == moving else 'theme-identity',
            'half-density' if (hand == 'right' or counter) and first.get('recurrence_class') != 'A' else 'retain', counter))
        mapping.extend([len(phrases)-1]*len(entries))
    result = ArrangementPlan(tuple(phrases), tuple(mapping),
        tuple(item.get('accompaniment_pattern') for item in form), home, moving,
        tuple(accompaniment_palette.items()), foreground_family=right_hand)
    if len(mapping) != len(form) or any(p.start+p.length > len(form) for p in phrases):
        raise ValueError('Arrangement must cover every bar exactly once')
    return result


def realize_arrangement(piece, harmonies, plan):
    """Resolve foreground feasibility before allocating accompaniment activity.

    A planned active hand may fall back to the bare theme. In that case the
    other hand retains its full figure. No generated LH notes are deleted to
    retrofit an independently selected RH texture.
    """
    from .melodic_vocabulary import realize_vocabulary
    from .patterns import realize_patterns, refresh_pattern_pedals
    refresh_pattern_pedals(piece)
    piece = realize_vocabulary(piece, harmonies, plan)
    from .countermelody import realize_countermelody
    piece = realize_countermelody(piece, harmonies, plan)
    active = {n['bar'] for n in piece['notes'] if n.get('voice') in ('figuration', 'countermelody')}
    return realize_patterns(piece, harmonies, plan, active_right_bars=active)
