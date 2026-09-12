"""Phrase-spanning intensity, independent of harmonic closure and section labels."""
import math


def shape_arch(plan, style, coherence):
    """Carry the last development phrase into its answer without an apex bar.

    Gentle characters retain local waves. Active characters get a larger swell,
    peaking before the seam so the answer is already part of the relaxation.
    This annotates realization/performance; harmony remains immutable.
    """
    development = [b for b in plan if b['section'] == 'development']
    release = [b for b in plan if b['section'] == 'release']
    before, after = development[-4:], release[:4]
    bridge = before + after
    gentle = style in ('spacious', 'reverie') or len(development) < 4
    peak = len(before) - 2 if len(before) > 2 else len(before) - 1
    start = min(.64, before[0]['tension'])
    top = .70 if gentle else .84
    end = after[-1]['tension']
    for i, item in enumerate(bridge):
        if i <= peak:
            x = i / max(1, peak)
            value = start + (top-start) * (.5-.5*math.cos(math.pi*x))
        else:
            x = (i-peak) / max(1,len(bridge)-1-peak)
            value = top + (end-top) * (.5-.5*math.cos(math.pi*x))
        item.update(crest_window=True, crest_peak=i==peak,
                    tension=round(value,3), energy=round(value,3))
    source = before[-1]
    for item in after:
        # Continue the established voice/register; literal thematic return has
        # its own later section. Do not restart the opening at this seam.
        item.update(melody_unit=source.get('melody_unit',0)+1,
                    melody_register=source.get('melody_register',0),
                    melody_variant=(source.get('melody_variant',0) + (1 if coherence < .5 else 0)) % 4, melody_literal=False,
                    development_support=True,
                    development_stride=source.get('development_stride',3))
        if 'development_bpm' in source:
            item['development_bpm'] = source['development_bpm']
    return dict(kind='gentle-wave' if gentle else 'phrase-crest',
                first_bar=bridge[0]['bar'], peak_bar=bridge[peak]['bar'],
                last_bar=bridge[-1]['bar'], version=1)
