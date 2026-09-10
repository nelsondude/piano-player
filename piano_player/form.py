"""Form owns section capacities; harmony owns the music within those spans.

A duration request cannot expand a quiet breath or thematic answer indefinitely.
Capabilities are explicit for every role, and the allocator distributes growth
only among roles that still have supported capacity.
"""
from dataclasses import dataclass
from types import MappingProxyType

@dataclass(frozen=True)
class RolePolicy:
    max_bars: int
    max_chord_hold: int
    purpose: str

ARCH_ROLES = MappingProxyType({
    'question': RolePolicy(8, 6, 'establish the theme'),
    'partial_answer': RolePolicy(8, 4, 'answer with supported melodic arrivals'),
    'opening_out': RolePolicy(16, 4, 'finite departure and preparation'),
    'retreat': RolePolicy(4, 4, 'brief quiet breath'),
    'development': RolePolicy(35, 4, 'finite climb with optional contrasting extension'),
    'apex': RolePolicy(1, 1, 'one summit'),
    'release': RolePolicy(12, 6, 'relax after the summit'),
    'changed_return': RolePolicy(8, 6, 'recognize the theme in its return'),
    'coda': RolePolicy(7, 6, 'close with at most a three-bar tail'),
})


def development_arc(bars):
    """A finite climb: establish, continue, optionally extend, arrive, prepare.

    Full harmonic units remain four bars, while the short final approach pairs
    with the apex. An extension uses related alternate harmonic material rather
    than returning to the opening departure.
    """
    if not 1 <= bars <= ARCH_ROLES['development'].max_bars:
        raise ValueError('development exceeds its supported arc')
    full, tail = divmod(bars, 4)
    roles = {
        0: (), 1: ('departure',), 2: ('departure','departure'),
        3: ('departure','departure','arrival'),
        4: ('departure','departure','continuation','arrival'),
        5: ('departure','departure','continuation','continuation','arrival'),
        6: ('departure','departure','continuation','continuation','arrival','arrival'),
        7: ('departure','departure','continuation','continuation','extension','arrival','arrival'),
        8: ('departure','departure','continuation','continuation','extension','extension','arrival','arrival'),
    }[full]
    return roles + (('prepare',) if tail else ())

_CANONICAL_SECTIONS = ("question", "partial_answer", "opening_out", "retreat",
                       "development", "apex", "release", "changed_return", "coda")
# These forms only vary the pre-development route.  Every route still earns a
# single apex, then resolves through release, changed return, and coda.
_ARRANGEMENTS = {
    "arch": _CANONICAL_SECTIONS,
    "echo": ("question", "partial_answer", "retreat", "opening_out",
             "development", "apex", "release", "changed_return", "coda"),
    "surge": ("question", "opening_out", "partial_answer", "retreat",
              "development", "apex", "release", "changed_return", "coda"),
}
_FORM_WEIGHT_BIAS = {
    "arch": {},
    "echo": {"opening_out": -1, "partial_answer": 3, "question": 1},
    "surge": {"opening_out": 3, "partial_answer": -1, "retreat": 1},
}


def allocate_arch(bars: int, variant: int, style=None, arrangement: str = "arch") -> list[tuple[str, int]]:
    """Allocate the narrative before selecting a single note or chord.

    The minimum form is deliberately complete at 16 bars.  Extra bars expand
    the rising-stakes development before the lone apex, rather than merely
    repeating an accompaniment pattern.
    """
    if not isinstance(bars, int) or isinstance(bars, bool) or not 16 <= bars <= 99:
        raise ValueError('A single developmental arch supports 16–99 bars; use refrain or ground for longer forms')
    if arrangement not in _ARRANGEMENTS:
        raise ValueError(f"unknown arrangement {arrangement!r}")
    names = _ARRANGEMENTS[arrangement]
    minimum_by_section = dict(zip(_CANONICAL_SECTIONS, (2, 2, 2, 1, 2, 1, 2, 2, 2)))
    minimum = [minimum_by_section[name] for name in names]
    # The apex is structurally one bar in every length.  Its surrounding
    # development, not a prolonged loud plateau, earns the moment.
    weights = ((3, 2, 3, 2, 10, 0, 3, 3, 2),
               (2, 3, 3, 2, 11, 0, 3, 2, 2),
               (3, 2, 2, 2, 9, 0, 3, 3, 2))[variant]
    if style is not None:
        weights = style.weights
    weights_by_section = dict(zip(_CANONICAL_SECTIONS, weights))
    weights = [max(0, weights_by_section[name] + _FORM_WEIGHT_BIAS[arrangement].get(name, 0))
               for name in names]
    remaining = bars - sum(minimum)
    allocation = minimum[:]
    if remaining:
        total = sum(weights)
        shares = [remaining * weight / total for weight in weights]
        whole = [int(value) for value in shares]
        for index, value in enumerate(whole):
            allocation[index] += value
        for _, index in sorted(((shares[i] - whole[i], i) for i in range(len(names))), reverse=True)[:remaining - sum(whole)]:
            allocation[index] += 1
    if bars >= 32:
        # Long forms are counted in four-bar sentences.  Keep the short
        # source/answer/transition roles present, but let the developmental
        # body and the coda absorb expansion so a 49-bar request stays 49
        # bars instead of creating an accidental one-bar phrase elsewhere.
        targets = allocation[:]
        development = names.index("development")
        apex = names.index("apex")
        coda = names.index("coda")
        regular = [i for i, name in enumerate(names)
                   if name not in ("development", "apex", "coda")]
        allocation = [2] * len(names)
        allocation[development] = 11       # 4k + 3 approach
        allocation[apex] = 1               # one explicit summit bar
        allocation[coda] = 4
        remaining = bars - sum(allocation)

        # At the compact 32-bar boundary there is not room for every role to
        # be a full sentence.  As soon as there is room, promote each role to
        # four bars before adding further four-bar units.
        while remaining >= 2 and any(allocation[i] < 4 for i in regular):
            candidates = [i for i in regular if allocation[i] < 4]
            index = max(candidates, key=lambda i: targets[i] - allocation[i])
            allocation[index] += 2
            remaining -= 2
        while remaining >= 4:
            candidates = [i for i in regular + [development]
                          if allocation[i] + 4 <= ARCH_ROLES[names[i]].max_bars]
            index = max(candidates, key=lambda i: targets[i] - allocation[i])
            allocation[index] += 4
            remaining -= 4
        # Odd requests and any residual even bars are intentional closing
        # extension, so all regular body spans retain their sentence shape.
        allocation[coda] += remaining
    elif bars >= 18 and bars % 2 == 0:
        # Allocate complete two-bar units, with the one-bar apex completing
        # the development's final four-bar sentence (3 + 1).
        targets = allocation[:]
        allocation = [3 if name == "development" else 1 if name == "apex" else 2
                      for name in names]
        while sum(allocation) < bars:
            candidates = [i for i, name in enumerate(names) if name != "apex"
                          and allocation[i] + 2 <= ARCH_ROLES[name].max_bars]
            index = max(candidates, key=lambda i: targets[i] - allocation[i])
            allocation[index] += 2
        development = names.index("development")
        if allocation[development] % 4 != 3:
            allocation[development] -= 2
            candidates = [i for i, name in enumerate(names)
                          if name not in ("development", "apex")]
            index = max(candidates, key=lambda i: targets[i] - allocation[i])
            allocation[index] += 2
    result = list(zip(names, allocation))
    if sum(allocation) != bars or any(length > ARCH_ROLES[role].max_bars for role, length in result):
        raise ValueError('arch allocation violates a section role capacity')
    return result
