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
from .harmonic_behavior import BEHAVIORS, choose_behavior, recipe
from .role_policy import PHRASE_ROLE_GRAPH, relation_for

VERSION = 5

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
    relation: str = 'continue'

@dataclass(frozen=True)
class HarmonicPlan:
    phrases: tuple[HarmonicPhrase, ...]
    chords: tuple[Harmony, ...]
    recalls: frozenset[str]
    source_bars: int
    behavior: str = 'question'
    bass_degrees: tuple[int, ...] = ()
    version: int = VERSION

# Repetition is a bounded statement/restatement, followed by a directed move.
# Finite paths may omit optional stages, but cannot renew departure after an
# arrival. Preparation exits to the next section.
# Backwards-compatible name for callers that inspect the planner's grammar.
# The graph's ownership now lives in the shared role-policy seam.
ROLE_GRAPH = PHRASE_ROLE_GRAPH

# Stable form material is also mode-native. Ground is an explicit invariant.
SUPPORT = MappingProxyType({mode: MappingProxyType(material) for mode, material in {
    'minor': dict(answer=(5,3,0,0), release=(0,5,3,0), returning=(0,0,3,0), ground=(0,5,3,4), breath=5),
    'major': dict(answer=(5,3,0,0), release=(0,5,3,0), returning=(0,0,3,0), ground=(0,5,3,4), breath=5),
    'dorian': dict(answer=(2,3,0,0), release=(0,1,6,0), returning=(0,0,6,0), ground=(0,1,6,3), breath=1),
    'mixolydian': dict(answer=(5,3,0,0), release=(0,5,3,0), returning=(0,0,3,0), ground=(0,5,3,6), breath=5),
}.items()})

def _chord(degree, mode):
    return Harmony(degree, degree == 4 and mode in ('minor','major'))


def _chord_supports(chord, degree):
    """Whether a scale-degree melody anchor is a member of ``chord``."""
    return (degree - chord.degree) % 7 in (0, 2, 4)


def _support_theme(chords, opening, theme, mode):
    """Adapt only unsupported source heads to a nearby diatonic support.

    The previous planner replaced every opening source bar with tonic.  A
    shaped theme only needs its head to be consonant; preserving the selected
    behavior's other bars retains its contour and modal identity.
    """
    if not theme or not opening:
        return
    raw = theme.get('degrees', ()) if isinstance(theme, dict) else ()
    if not raw:
        return
    candidates = (0, 5, 3, 1, 2, 6, 4)
    # ``degrees`` is a note-event sequence, often with several events in one
    # bar.  Only its first event is the source head for harmonic support.
    melodic_degree = int(theme.get('head_degree', raw[0])) % 7
    for index, item in enumerate(opening):
        if index:
            break
        chord = chords[item['bar']]
        if _chord_supports(chord, melodic_degree):
            continue
        for degree in candidates:
            candidate = _chord(degree, mode)
            if _chord_supports(candidate, melodic_degree):
                chords[item['bar']] = candidate
                break


def _role_recipe(mode, behavior, role, length):
    """Resolve a bounded role sentence, including an intentional short tail."""
    if length < 1:
        return ()
    return recipe(mode, behavior, role)[:length]


def _bass_for(chord, behavior, offset, *, role=None, ground=False, final=False):
    if ground or final:
        return chord.degree
    members = (chord.degree, (chord.degree + 2) % 7,
               (chord.degree + 4) % 7)
    if behavior == 'hovering':
        # Keep a tonic pedal through chords that contain it; release to the
        # root only when the mode-native chord cannot support tonic.
        target = 0
    elif behavior == 'rocking':
        # Keep the two-chord alternation audible in the low register.
        target = chord.degree
    elif behavior == 'descending':
        target = (0, 6, 5, 4)[offset % 4]
    else:
        target = chord.degree
    return min(members, key=lambda value: abs(value - target))


def _relation(section, role):
    # Ground is a form-level invariant, not one of the mobile phrase roles.
    # Keep its existing metadata relation while routing all section semantics
    # through the shared policy table.
    if role == 'ground':
        return 'ground'
    # ``section`` here is the blueprint section identifier, not always the
    # public section label (for example ``refrain-a2`` or ``episode-1``).
    # Those identifiers intentionally had the old fallback relation of their
    # phrase intent.  Keep that metadata contract while canonical labels use
    # the shared policy table.
    if isinstance(section, str) and (
            section.startswith('refrain-a') or section.startswith('episode-') or
            section.startswith('ground-') or section == 'subtractive-coda'):
        return role
    return relation_for(section, role)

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

def plan_harmony(plan, *, mode, blueprint, seed, coherence, character,
                 theme=None, behavior=None, recent_behaviors=()):
    """Resolve form and recall requirements into a validated immutable plan.

    Input bar dictionaries are read-only here. Their phrase IDs denote melodic
    phrases (often two bars); harmonic phrases are separately represented.
    Invalid form coverage raises ValueError before any notes are emitted.
    """
    if mode not in SCALES or blueprint not in ('developmental_arch','refrain','ground'):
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
    selected_behavior = ('ground' if blueprint == 'ground' else
                         choose_behavior(seed, mode, recent=recent_behaviors,
                                         requested=behavior))
    chords = []
    spans = []
    for section_id, iterator in groupby(plan, key=lambda b:b['blueprint_section']):
        passage = list(iterator)
        section = passage[0]['section']
        n = len(passage)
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
                    # A compact tail is the ending of its selected behavior,
                    # never a fresh random recipe or a stretched chord slot.
                    degrees = _role_recipe(mode, selected_behavior, 'prepare', length)
                    intent = 'prepare'
                else:
                    if arc is not None:
                        intent = arc.roles[unit]
                    elif arch_roles is not None:
                        intent = arch_roles[unit]
                    else:
                        raise ValueError('mobile passage has no finite arc')
                    degrees = _role_recipe(mode, selected_behavior,
                                            intent if intent in ('departure', 'continuation', 'extension', 'arrival', 'prepare')
                                            else 'continuation', length)
                    if blueprint == 'developmental_arch' and section == 'development' and intent == 'prepare':
                        # Open harmonic motion through the peak, with no tonic
                        # full stop before the easing phrase.
                        degrees = _role_recipe(mode, selected_behavior, 'prepare', length)
                    if arc is not None and intent == 'departure':
                        # Two-bar harmonic spans establish the idea; the later
                        # continuation uses one-bar spans and audibly accelerates.
                        degrees = (degrees[0], degrees[0], degrees[1], degrees[1])
            elif section == 'question':
                degrees = _role_recipe(mode, selected_behavior, 'question', length)
            elif section == 'partial_answer':
                degrees = _role_recipe(mode, selected_behavior, 'answer', length)
            elif section == 'retreat':
                # Leave the preceding arrival, then settle quietly while
                # retaining the score's selected harmonic identity.
                degrees = _role_recipe(mode, selected_behavior, 'release', length)
            elif section == 'release':
                degrees = _role_recipe(mode, selected_behavior, 'release', length)
            elif section == 'changed_return':
                degrees = _role_recipe(mode, selected_behavior, 'return', length)
            elif section == 'coda':
                degrees = (0,)*length
            else:
                raise ValueError(f'unsupported harmonic section {section}')
            start = len(chords)
            chords.extend(_chord(d,mode) for d in degrees)
            spans.append((start,length,section_id,intent,
                          f'{mode}:{selected_behavior}:{intent}'))
    # Resolve thematic support and recalls BEFORE freezing. Development recalls
    # keep their planned harmonic phrase, adapting the recognizable melodic head.
    if blueprint != 'ground':
        _support_theme(chords, opening[:source_bars], theme, mode)
        for section, iterator in groupby(plan, key=lambda b: b['section']):
            passage = list(iterator)
            if section != 'partial_answer':
                continue
            # A tonic melody note can be supported by a non-tonic chord.  Only
            # the section endpoints are tonic roots; doing this for every
            # short melodic phrase would erase the selected answer behavior.
            if passage:
                chords[passage[0]['bar']] = Harmony(0)
                chords[passage[-1]['bar']] = Harmony(0)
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
        if section=='changed_return' and local==0:
            eligible,threshold = True,0.
        if (blueprint == 'refrain' and first.get('recurrence_class') == 'A'
                and first is not opening[0]):
            eligible, threshold = True, 0.
        if eligible and coherence>=threshold:
            recalls.add(phrase)
            development_recalled |= section=='development'
            if (blueprint != 'ground' and section != 'development'
                    and first['blueprint_section'] != opening[0]['blueprint_section']):
                for offset,item in enumerate(group[:source_bars]):
                    protected = blueprint=='developmental_arch' and section=='changed_return' and item['local']==item['length']-1
                    if not protected:
                        chords[item['bar']] = chords[offset]
    # Refrain A sections are complete four-bar returns.  Copy the whole source
    # span so a two-bar melodic grouping cannot turn a return into a repeated
    # two-bar harmonic reset. Developmental arches settle their return tail
    # onto tonic; refrain A returns retain the complete source span.
    if blueprint == 'refrain':
        opening_section = opening[0]['blueprint_section']
        opening_items = [item for item in plan
                         if item['blueprint_section'] == opening_section]
        for section_id, iterator in groupby(plan, key=lambda b: b['blueprint_section']):
            passage = list(iterator)
            if (section_id != opening_section and passage
                    and passage[0].get('recurrence_class') == 'A'):
                for offset, item in enumerate(passage[:len(opening_items)]):
                    chords[item['bar']] = chords[opening_items[offset]['bar']]
    # Every developmental-arch changed return resolves its final local bar
    # before the global coda. Recall may copy a source prefix, but it cannot
    # leave that return hanging on a preparation chord.
    for item in plan:
        if (blueprint == 'developmental_arch' and item['section'] == 'changed_return'
                and item['local'] == item['length'] - 1):
            chords[item['bar']] = Harmony(0)
    # The final cadence is an explicit form requirement, including odd tails.
    chords[-2:] = [_chord(approach,mode),Harmony(0)]
    # The closing cadence remains root-position in the plan.  Elsewhere the
    # selected behavior supplies bounded, chord-member inversions to the bass.
    bass_list = []
    for start, length, _section_id, role, _pattern in spans:
        for local, chord in enumerate(chords[start:start + length]):
            absolute = start + local
            bass_list.append(_bass_for(
                chord, selected_behavior, local, role=role,
                ground=blueprint == 'ground',
                final=absolute >= len(chords) - 2))
    bass_degrees = tuple(bass_list)
    phrases = tuple(HarmonicPhrase(start,length,section,role,pattern,
                     tuple(chords[start:start+length]),
                     _cadence(chords[max(0,start+length-2):start+length],mode),
                     _relation(section, role))
                    for start,length,section,role,pattern in spans)
    result = HarmonicPlan(phrases,tuple(chords),frozenset(recalls),source_bars,
                          selected_behavior,bass_degrees)
    validate_plan(result, mode=mode, blueprint=blueprint)
    return result


def validate_plan(result, *, mode, blueprint):
    """Enforce structural contracts at the same seam used by the composer."""
    if result.behavior not in (BEHAVIORS if blueprint != 'ground' else ('ground',)):
        raise ValueError('unknown harmonic behavior in plan')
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
        if phrase.role in ROLE_GRAPH and phrase.length == 4:
            unique = len(set(phrase.chords))
            behavior = result.behavior
            if blueprint == 'refrain' and phrase.role == 'departure':
                # Refrain presentation deliberately holds each chord for two
                # bars before continuing; this is a bounded rhythm contract.
                valid_motion = unique >= 2
            elif behavior == 'rocking':
                valid_motion = unique >= 2
            elif behavior == 'hovering':
                # Two held pairs are intentional motion for this family.
                valid_motion = unique >= 2 and max(len(tuple(run)) for _, run in groupby(phrase.chords)) <= 3
            elif behavior == 'descending':
                valid_motion = unique >= 3
            else:
                valid_motion = unique >= (2 if blueprint == 'refrain' and phrase.role == 'departure' else 3)
            if not valid_motion:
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
    if len(result.bass_degrees) != len(result.chords):
        raise ValueError('bass degree plan must cover every chord')
    for chord, bass in zip(result.chords, result.bass_degrees):
        if not 0 <= bass < 7 or (bass - chord.degree) % 7 not in (0, 2, 4):
            raise ValueError('bass degree must be a member of its chord')
