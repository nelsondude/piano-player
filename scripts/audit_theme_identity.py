"""Black-box audit of theme identity and one-axis development.

This intentionally ignores theme-operation, recall, and development-change
metadata.  It inspects the notes the composer emits and uses bar section and
phrase boundaries only to locate comparable musical spans.
"""

from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from statistics import median
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from piano_player.composition import compose
from piano_player.styles import STYLES


LENGTHS = (16, 24, 32, 48, 80, 96)
COHERENCES = (0.0, 0.7, 1.0)
TEXTURES = (0.0, 0.5, 1.0)
RIGHT_HAND = {
    "motif", "appoggiatura", "resolution", "inner-answer",
    "suspension-preparation", "suspension", "suspension-resolution",
    "final-neighbor",
}


@dataclass(frozen=True)
class Failure:
    objective: int
    style: str
    bars: int
    coherence: float
    texture: float
    seed: int
    detail: str


def _section_bars(piece, section):
    return [index for index, bar in enumerate(piece["bars"])
            if bar["section"] == section]


def _phrase_bar_groups(piece, section):
    groups = []
    for index in _section_bars(piece, section):
        if not groups or piece["bars"][index]["phrase"] != piece["bars"][groups[-1][0]]["phrase"]:
            groups.append([index])
        else:
            groups[-1].append(index)
    return groups


def _notes(piece, bars, roles=None):
    selected = set(bars)
    return sorted(
        (note for note in piece["notes"]
         if note["bar"] in selected and (roles is None or note["role"] in roles)),
        key=lambda note: (note["beat"], note["pitch"], note["role"]),
    )


def _motif(piece, bars):
    return _notes(piece, bars, {"motif"})


def _relative_signature(notes, origin):
    return tuple((round(note["beat"] - origin, 4), note["pitch"]) for note in notes)


def _iois(notes):
    return tuple(round(b["beat"] - a["beat"], 4) for a, b in zip(notes, notes[1:]))


def _intervals(notes):
    return tuple(b["pitch"] - a["pitch"] for a, b in zip(notes, notes[1:]))


def _objective_1_and_2(piece):
    hook_problems = []
    answer_problems = []
    question_groups = _phrase_bar_groups(piece, "question")
    answer_groups = _phrase_bar_groups(piece, "partial_answer")
    if not question_groups or not answer_groups:
        return ["missing question phrase"], ["missing partial-answer phrase"]
    # The source phrase is scaled to the style's phrase length, so recover the
    # two hooks from their sounding order rather than assuming beat four.
    question_bars = _section_bars(piece, "question")
    question = _motif(piece, question_bars)
    answer = _motif(piece, answer_groups[0])
    a_origin = answer_groups[0][0] * 4.0
    first = question[:3]
    repeated = question[3:6]
    answering = answer[:3]
    if len(first) != 3 or len(repeated) != 3:
        hook_problems.append("question does not sound two complete three-note hooks")
    elif _iois(first) == (1.0, 1.0):
        hook_problems.append("opening hook has equal IOIs and lacks the required rhythmic profile")
    elif _iois(first) != _iois(repeated) or _intervals(first) != _intervals(repeated):
        hook_problems.append("second question hook does not repeat the opening rhythm and contour")
    if len(first) == 3 and len(answering) == 3:
        if (_iois(first), tuple(n["pitch"] for n in first)) != (
                _iois(answering), tuple(n["pitch"] for n in answering)):
            answer_problems.append("answer does not begin with the same sounding hook")
    else:
        answer_problems.append("answer does not sound a complete three-note hook")
    if not question or question[-1]["pitch"] % 12 == piece["tonic"]:
        answer_problems.append("question's final motif note is not audibly open")
    if not answer:
        answer_problems.append("answer has no motif notes")
    else:
        arrival = answer[-1]
        end_beat = (answer_groups[0][-1] + 1) * 4.0
        earlier_durations = [note["duration"] for note in answer[:-1]]
        if arrival["pitch"] % 12 != piece["tonic"]:
            answer_problems.append("answer's final motif note is not tonic")
        if round(arrival["beat"] % 4, 4) not in (0.0, 2.0):
            answer_problems.append("answer's tonic does not arrive on a strong half-bar beat")
        if end_beat - arrival["beat"] < 1.5:
            answer_problems.append("answer leaves less than 1.5 score beats after its arrival")
        if earlier_durations and arrival["duration"] < median(earlier_durations) * 1.25:
            answer_problems.append("answer arrival is not materially longer than the preceding line")
        phrase_end_time = piece["bars"][answer_groups[0][-1]]["end"]
        sounding_rest = phrase_end_time - (arrival["start"] + arrival["duration"])
        if sounding_rest < 0.12:
            answer_problems.append("answer leaves less than 120ms of audible breath after its arrival")
    return hook_problems, answer_problems


def _objective_4(piece):
    returning = _phrase_bar_groups(piece, "changed_return")
    opening = _phrase_bar_groups(piece, "question")
    if not returning or not opening:
        return ["missing opening or changed-return phrase"]
    return_bars = returning[0]
    span = len(return_bars) * 4.0
    opening_origin = opening[0][0] * 4.0
    return_origin = return_bars[0] * 4.0
    opening_notes = [n for n in _motif(piece, opening[0]) if n["beat"] < opening_origin + span - 1e-6]
    return_notes = _motif(piece, return_bars)
    problems = []
    if _relative_signature(opening_notes, opening_origin) != _relative_signature(return_notes, return_origin):
        problems.append("first changed-return phrase is not a literal sounding recall over its available span")
    apex = _notes(piece, _section_bars(piece, "apex"))
    if return_origin <= min((n["beat"] for n in apex), default=-1):
        problems.append("changed return does not occur after the apex")
    final_resolutions = [n for n in piece["notes"] if n["role"] == "resolution"]
    if not final_resolutions or return_origin >= final_resolutions[-1]["beat"]:
        problems.append("changed return does not precede the final resolution")
    apex_motif = [n for n in apex if n["role"] == "motif"]
    if not apex_motif or not return_notes:
        problems.append("apex or changed return has no motif notes for release comparison")
    else:
        if median(n["velocity"] for n in return_notes) >= median(n["velocity"] for n in apex_motif):
            problems.append("changed return does not release below apex motif velocity")
        if median(n["pitch"] for n in return_notes) >= median(n["pitch"] for n in apex_motif):
            problems.append("changed return does not release below apex motif register")
        if max(n["pitch"] for n in return_notes) >= max(n["pitch"] for n in apex_motif):
            problems.append("changed return retains or exceeds the apex's melodic ceiling")
    return problems


def _sentence(piece, bars):
    origin = bars[0] * 4.0
    motif = _motif(piece, bars)
    accompaniment = _notes(piece, bars, {n["role"] for n in piece["notes"]
                                         if n["role"] not in RIGHT_HAND and n["role"] != "bass"})
    bass = _notes(piece, bars, {"bass"})
    rhythm = tuple(round(n["beat"] - origin, 4) for n in motif)
    intervals = _intervals(motif)
    pitches = tuple(n["pitch"] for n in motif)
    accompaniment_onsets = tuple(round(n["beat"] - origin, 4) for n in accompaniment)
    harmony = tuple(next((n["pitch"] % 12 for n in bass if abs(n["beat"] - bar * 4) < .01), None)
                    for bar in bars)
    bpms = [240.0 / (piece["bars"][bar]["end"] - piece["bars"][bar]["start"])
            for bar in bars]
    return {"rhythm": rhythm, "intervals": intervals, "pitches": pitches,
            "accompaniment": accompaniment_onsets, "harmony": harmony,
            "bpm": median(bpms)}


def _objective_3(piece, require_change=True):
    development = _section_bars(piece, "development")
    full = len(development) // 4
    if full < 2:
        return [], 0, 0
    sentences = [_sentence(piece, development[index * 4:(index + 1) * 4])
                 for index in range(full)]
    problems = []
    masked = 0
    seen_axes = Counter()
    for index, (before, after) in enumerate(zip(sentences, sentences[1:]), 1):
        if before["rhythm"] != after["rhythm"] or before["intervals"] != after["intervals"]:
            problems.append(f"development sentences {index-1}->{index} alter melody rhythm/intervals")
            continue
        shifts = {b - a for a, b in zip(before["pitches"], after["pitches"])}
        register_changed = len(shifts) == 1 and next(iter(shifts), 0) != 0
        if register_changed and abs(next(iter(shifts))) % 12:
            problems.append(f"development sentences {index-1}->{index} use a non-octave register shift")
        elif len(shifts) > 1:
            problems.append(f"development sentences {index-1}->{index} do not preserve one uniform register")
        changes = {
            "register": register_changed,
            "accompaniment": before["accompaniment"] != after["accompaniment"],
            "harmony": before["harmony"] != after["harmony"],
            "pacing": abs(after["bpm"] / before["bpm"] - 1.0) >= 0.04,
        }
        active = [name for name, changed in changes.items() if changed]
        if len(active) > 1 or (require_change and len(active) != 1):
            problems.append(f"development sentences {index-1}->{index} change {active or 'no axis'}")
        elif not active:
            masked += 1
        else:
            seen_axes[active[0]] += 1
    return problems, len(sentences) - 1, masked


def audit_piece(piece, *, require_development_change=True):
    """Return objective failures and coverage for one already-composed piece."""
    objective_1, objective_2 = _objective_1_and_2(piece)
    objective_3, comparisons, masked = _objective_3(piece, require_development_change)
    objective_4 = _objective_4(piece)
    return {
        "passed": not any((objective_1, objective_2, objective_3, objective_4)),
        "development_sentence_transitions": comparisons,
        "masked_development_transitions": masked,
        "failures": {
            "1": objective_1,
            "2": objective_2,
            "3": objective_3,
            "4": objective_4,
        },
    }


def audit(styles=tuple(STYLES), lengths=LENGTHS, coherences=COHERENCES,
          textures=TEXTURES, seeds=range(20)):
    failures = []
    comparisons = 0
    masked = 0
    cases = 0
    for style in styles:
        for bars in lengths:
            for coherence in coherences:
                for texture in textures:
                    for seed in seeds:
                        cases += 1
                        piece = compose(seed, bars=bars, style=style, coherence=coherence,
                                        customization={"texture": texture})
                        result = audit_piece(piece, require_development_change=texture == 0.5)
                        for objective in (1, 2, 3, 4):
                            problems = result["failures"][str(objective)]
                            for detail in problems:
                                failures.append(Failure(objective, style, bars, coherence,
                                                        texture, seed, detail))
                        comparisons += result["development_sentence_transitions"]
                        masked += result["masked_development_transitions"]
    return cases, comparisons, masked, failures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed-count", type=int, default=20)
    parser.add_argument("--max-failures", type=int, default=100)
    args = parser.parse_args()
    cases, comparisons, masked, failures = audit(seeds=range(args.seed_count))
    print(f"Audited {cases} pieces and {comparisons} complete development-sentence transitions.")
    print(f"Texture extremes masked {masked} accompaniment-only transitions; all were checked for other changes.")
    if failures:
        counts = Counter(f.objective for f in failures)
        print("FAIL " + ", ".join(f"objective {key}: {value}" for key, value in sorted(counts.items())))
        for failure in failures[:args.max_failures]:
            print(f"O{failure.objective} style={failure.style} bars={failure.bars} "
                  f"coherence={failure.coherence:g} texture={failure.texture:g} "
                  f"seed={failure.seed}: {failure.detail}")
        if len(failures) > args.max_failures:
            print(f"... {len(failures) - args.max_failures} additional failures omitted")
        raise SystemExit(1)
    print("PASS: all applicable note-level theme objectives passed.")


if __name__ == "__main__":
    main()
