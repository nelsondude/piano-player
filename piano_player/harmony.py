"""Single owner of harmonic form, before melody or performance realization.

The role graph orders complete phrases, never individual random chord steps.
All degree choices are native to the resolved mode. The public result is frozen;
recall constraints are resolved here, not patched into the progression later.
"""
from dataclasses import dataclass
from itertools import groupby
from types import MappingProxyType
import random

from .tonality import SCALES, LABELS
from .episodes import episode_arc
from .form import ARCH_ROLES, development_arc

VERSION = 3

@dataclass(frozen=True)
class Harmony:
    degree: int
    seventh: bool = False

    def root(self, tonic, scale=SCALES['minor']):
        return (tonic + scale[self.degree]) % 12

    def label(self, scale=SCALES['minor']):
        mode = next(name for name, intervals in SCALES.items() if intervals == scale)
        return LABELS[mode][self.degree] + ('7' if self.seventh else '')

@dataclass(frozen=True)
class HarmonicPhrase:
    start: int
    length: int
    section: str
    role: str
    pattern: str
    chords: tuple[Harmony, ...]
    cadence: str

@dataclass(frozen=True)
class HarmonicPlan:
    phrases: tuple[HarmonicPhrase, ...]
    chords: tuple[Harmony, ...]
    recalls: frozenset[str]
    source_bars: int
    version: int = VERSION

# Repetition is a bounded statement/restatement, followed by a directed move.
# Finite paths may omit optional stages, but cannot renew departure after an
# arrival. Preparation exits to the next section.
ROLE_GRAPH = MappingProxyType({
    'departure': ('continuation','arrival'), 'continuation': ('extension','arrival'),
    'extension': ('arrival',), 'arrival': ('prepare',), 'prepare': (),
})

# Two related families per mode. Degree indices are zero-based; the phrases
# are deliberately authored in each mode, not converted from minor afterward.
PHRASES = MappingProxyType({
    'minor': (
        ((0,5,3,0), (5,2,3,4), (3,0,4,0), (5,3,4,0)),
        ((0,2,5,0), (3,5,3,4), (5,3,4,0), (2,3,4,0))),
    'major': (
        ((0,5,3,0), (5,1,3,4), (3,0,4,0), (5,1,4,0)),
        ((0,3,5,0), (1,5,3,4), (5,3,4,0), (3,1,4,0))),
    'dorian': (
        ((0,3,6,0), (2,6,1,3), (6,1,3,0), (1,6,3,0)),
        ((0,6,3,0), (1,3,2,6), (2,6,3,0), (6,1,3,0))),
    'mixolydian': (
        ((0,6,3,0), (5,3,1,6), (3,1,6,0), (5,3,6,0)),
        ((0,3,6,0), (1,5,3,6), (5,3,6,0), (3,1,6,0))),
})
# Stable form material is also mode-native. Ground is an explicit invariant.
SUPPORT = MappingProxyType({mode: MappingProxyType(material) for mode, material in {
    'minor': dict(answer=(5,3,0,0), release=(0,5,3,0), returning=(0,0,3,0), ground=(0,5,3,4), breath=5),
    'major': dict(answer=(5,3,0,0), release=(0,5,3,0), returning=(0,0,3,0), ground=(0,5,3,4), breath=5),
    'dorian': dict(answer=(2,3,0,0), release=(0,1,6,0), returning=(0,0,6,0), ground=(0,1,6,3), breath=1),
    'mixolydian': dict(answer=(5,3,0,0), release=(0,5,3,0), returning=(0,0,3,0), ground=(0,5,3,6), breath=5),
}.items()})

def _chord(degree, mode):
    return Harmony(degree, degree == 4 and mode in ('minor','major'))

def _cadence(chords, mode):
    if len(chords) < 2:
        return 'continue'
    before, last = chords[-2].degree, chords[-1].degree
    approach = {'minor':4,'major':4,'dorian':3,'mixolydian':6}[mode]
    if last == 0 and (before == approach or mode in ('minor','major') and before != 0):
        return 'local-tonic' if mode in ('minor','major') else 'modal-arrival'
    if last == approach and before != last:
        return 'half' if mode in ('minor','major') else 'modal-preparation'
    return 'continue'

def plan_harmony(plan, *, mode, blueprint, seed, coherence, character):
    """Resolve form and recall requirements into a validated immutable plan.

    Input bar dictionaries are read-only here. Their phrase IDs denote melodic
    phrases (often two bars); harmonic phrases are separately represented.
    Invalid form coverage raises ValueError before any notes are emitted.
    """
    if mode not in PHRASES or blueprint not in ('developmental_arch','refrain','ground'):
        raise ValueError('unsupported harmonic mode or blueprint')
    if not plan or any(item['bar'] != i for i,item in enumerate(plan)):
        raise ValueError('harmonic form must cover consecutive bars from zero')
    groups = {}
    for item in plan:
        groups.setdefault(item['phrase'], []).append(item)
    opening = next(iter(groups.values()))
    release = next((g for g in groups.values() if g[0]['section']=='release'), opening)
    home = next((g for g in groups.values() if g[0]['section']=='changed_return'), opening)
    source_bars = min(len(opening),len(release),len(home))
    approach = {'minor':4,'major':4,'dorian':3,'mixolydian':6}[mode]
    support = SUPPORT[mode]
    chords = []
    spans = []
    for section_id, iterator in groupby(plan, key=lambda b:b['blueprint_section']):
        passage = list(iterator)
        section = passage[0]['section']
        n = len(passage)
        family = random.Random(f'harmony-v1:{seed}:{section_id}').randrange(2)
        if blueprint == 'refrain' and section == 'development':
            family = 1 - random.Random(f'harmony-v1:{seed}:episode-b').randrange(2)
        arc = episode_arc(n) if blueprint == 'refrain' and section in ('opening_out','development') else None
        arch_roles = (development_arc(n) if blueprint == 'developmental_arch' and section == 'development'
                      else episode_arc(n).roles if blueprint == 'developmental_arch' and section == 'opening_out' else None)
        full = n // 4
        for local in range(0,n,4):
            length = min(4,n-local)
            unit = local // 4
            intent = section
            if blueprint == 'ground':
                degrees = tuple(support['ground'][(passage[local]['bar']+j)%4] for j in range(length))
                intent = 'ground'
            elif section in ('opening_out','development'):
                if length < 4:
                    # Explicit compact transition; never endpoint-resample a
                    # longer phrase. Arch's last 3 bars prepare its one-bar apex.
                    departure = {'minor':3,'major':3,'dorian':6,'mixolydian':5}[mode]
                    continuation = {'minor':3,'major':1,'dorian':1,'mixolydian':3}[mode]
                    degrees = {1:(approach,),2:(departure if section=='opening_out' else continuation,approach),
                               3:(0,approach,approach)}[length]
                    intent = 'prepare'
                else:
                    if arc is not None:
                        intent = arc.roles[unit]
                    elif arch_roles is not None:
                        intent = arch_roles[unit]
                    else:
                        raise ValueError('mobile passage has no finite arc')
                    index = ('departure','continuation','arrival','prepare').index(intent if intent != 'extension' else 'continuation')
                    phrase_family = 1 - family if intent == 'extension' else family
                    degrees = PHRASES[mode][phrase_family][index]
                    if arc is not None and intent == 'departure':
                        # Two-bar harmonic spans establish the idea; the later
                        # continuation uses one-bar spans and audibly accelerates.
                        degrees = (degrees[0], degrees[0], degrees[1], degrees[1])
            elif section == 'question':
                degrees = (0,0,3,approach)[:length]
            elif section == 'partial_answer':
                degrees = support['answer'][:length]
            elif section == 'retreat':
                # Leave the preceding tonic arrival, then settle quietly.
                # A breath is bounded by form; it is not an unlimited pedal.
                breath = 3 if mode == 'dorian' else support['breath']
                degrees = tuple(breath if j < max(1, length // 2) else 0 for j in range(length))
            elif section == 'apex':
                degrees = (0,)*length
            elif section == 'release':
                degrees = support['release'][:length]
            elif section == 'changed_return':
                degrees = support['returning'][:length]
            elif section == 'coda':
                degrees = (0,)*length
            else:
                raise ValueError(f'unsupported harmonic section {section}')
            start = len(chords)
            chords.extend(_chord(d,mode) for d in degrees)
            spans.append((start,length,section_id,intent,f'{mode}:{family}:{intent}'))
    # Resolve thematic support and recalls BEFORE freezing. Development recalls
    # keep their planned harmonic phrase, adapting the recognizable melodic head.
    if blueprint != 'ground':
        for item in opening[:source_bars]:
            chords[item['bar']] = Harmony(0)
        for section, iterator in groupby(plan, key=lambda b: b['section']):
            passage = list(iterator)
            if section != 'partial_answer':
                continue
            # A tonic melody note can be supported by a non-tonic chord.
            # Resolving both ends of each two-bar style phrase to tonic ROOT
            # used to erase every chord in Driving's answer.
            for group in groups.values():
                if group[0]['section'] != section:
                    continue
                for item in (group[0], group[-1]):
                    chord = chords[item['bar']]
                    if 0 not in (chord.degree, (chord.degree+2)%7, (chord.degree+4)%7):
                        chords[item['bar']] = _chord(3, mode)
            chords[passage[0]['bar']] = chords[passage[-1]['bar']] = Harmony(0)
    recalls = set()
    development_recalled = False
    for phrase,group in groups.items():
        first = group[0]
        section,local = first['section'],first['local']
        eligible = (blueprint=='developmental_arch' and section=='development'
                    and local%4==0 and local+source_bars<=first['length']-2)
        threshold = random.Random(f'recall:{seed}:{phrase}').uniform(.45,.95)
        if eligible and not development_recalled:
            threshold = .15
        if blueprint=='developmental_arch' and section=='release' and local==0:
            eligible = True
            if not development_recalled:
                threshold = .15
        if section=='changed_return' and local==0:
            eligible,threshold = True,0.
        if blueprint=='refrain' and first.get('recurrence_class')=='A' and first is not opening[0]:
            eligible,threshold = True,0.
        if eligible and coherence>=threshold:
            recalls.add(phrase)
            development_recalled |= section=='development'
            if blueprint!='ground' and section!='development':
                for offset,item in enumerate(group[:source_bars]):
                    protected = blueprint=='developmental_arch' and section=='changed_return' and item['local']==item['length']-1
                    if not protected:
                        chords[item['bar']] = chords[offset]
    # The final cadence is an explicit form requirement, including odd tails.
    chords[-2:] = [_chord(approach,mode),Harmony(0)]
    phrases = tuple(HarmonicPhrase(start,length,section,role,pattern,
                     tuple(chords[start:start+length]),_cadence(chords[max(0,start+length-2):start+length],mode))
                    for start,length,section,role,pattern in spans)
    result = HarmonicPlan(phrases,tuple(chords),frozenset(recalls),source_bars)
    validate_plan(result, mode=mode, blueprint=blueprint)
    return result


def validate_plan(result, *, mode, blueprint):
    """Enforce structural contracts at the same seam used by the composer."""
    cursor = 0
    previous = None
    repeats = 0
    for phrase in result.phrases:
        if phrase.start != cursor or not 1 <= phrase.length <= 4 or len(phrase.chords)!=phrase.length:
            raise ValueError('harmonic phrases must cover the form exactly')
        if phrase.chords != result.chords[cursor:cursor+phrase.length]:
            raise ValueError('harmonic phrase and flattened chords disagree')
        if phrase.cadence != _cadence(result.chords[max(0,cursor+phrase.length-2):cursor+phrase.length], mode):
            raise ValueError('cadence disagrees with realized harmonic phrase')
        if phrase.role in ROLE_GRAPH and phrase.length==4:
            if len(set(phrase.chords)) < (2 if blueprint == 'refrain' and phrase.role == 'departure' else 3):
                raise ValueError('mobile phrase lost its harmonic motion')
        if phrase.role in ROLE_GRAPH and previous is not None and previous.section == phrase.section:
            if previous.role == phrase.role:
                repeats += 1
                if repeats > 2:
                    raise ValueError('mobile phrase restatement exceeds its two-phrase group')
            else:
                repeats = 1
                if phrase.role != 'prepare' and phrase.role not in ROLE_GRAPH[previous.role]:
                    raise ValueError('invalid harmonic phrase-role transition')
        else:
            repeats = 1
        previous = phrase
        cursor += phrase.length
    if cursor != len(result.chords):
        raise ValueError('harmonic plan leaves uncovered bars')
    if any(not 0<=c.degree<7 or (c.seventh and c.degree!=4) for c in result.chords):
        raise ValueError('invalid chord in harmonic plan')
    approach = {'minor':4,'major':4,'dorian':3,'mixolydian':6}[mode]
    if result.chords[-2:] != (_chord(approach,mode),Harmony(0)):
        raise ValueError('harmonic plan does not resolve its ending')
    if blueprint == 'developmental_arch':
        for section, group in groupby(result.phrases, key=lambda p: p.section):
            phrases = tuple(group)
            policy = ARCH_ROLES[section]
            chords = tuple(c for p in phrases for c in p.chords)
            if len(chords) > policy.max_bars:
                raise ValueError(f'{section} exceeds its form capacity')
            if max(len(tuple(run)) for _, run in groupby(chords)) > policy.max_chord_hold:
                raise ValueError(f'{section} has an unsupported harmonic plateau')
            if section == 'partial_answer' and len(chords) >= 4 and len(set(chords)) < 2:
                raise ValueError('answer support constraints erased harmonic movement')
            expected = (development_arc(len(chords)) if section == 'development'
                        else episode_arc(len(chords)).roles if section == 'opening_out' else None)
            if expected is not None and tuple(p.role for p in phrases) != expected:
                raise ValueError(f'{section} does not follow its finite arc')
    if blueprint == 'refrain':
        for section, group in groupby(result.phrases, key=lambda p: p.section):
            phrases = tuple(group)
            if section.startswith('episode-'):
                expected = episode_arc(sum(p.length for p in phrases)).roles
                if tuple(p.role for p in phrases) != expected:
                    raise ValueError('episode does not follow its finite arc')
    if blueprint=='ground':
        ground = SUPPORT[mode]['ground']
        if any(c != _chord(ground[i%4],mode) for i,c in enumerate(result.chords[:-2])):
            raise ValueError('ground changed before its final cadence')
