"""Independent emitted-note audit for coordinated harmony and melody variation.

The audit deliberately reads sounded notes and bar boundaries.  Generator
metadata is retained in the report as evidence, but never decides whether a
melody is familiar or changed.  Four-bar units are the smallest comparison
window; eight-bar bodies are represented by adjacent unit pairs.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from piano_player.composition import compose
from piano_player.styles import STYLES


MELODY_ROLES = {"motif"}
BODY_SECTIONS = {"development", "opening_out", "episode", "episode-b", "episode-c"}


def _meter_beats(piece):
    meter = piece.get("meter", {})
    return 4.0 * meter.get("numerator", 4) / meter.get("denominator", 4)


def _body_bar_ids(piece):
    """Return contiguous body bars, preserving section changes as boundaries."""
    ids = []
    for index, bar in enumerate(piece.get("bars", [])):
        section = bar.get("section", "")
        if section in BODY_SECTIONS or section.startswith("episode"):
            ids.append(index)
    return ids


def _body_runs(piece):
    """Contiguous runs of one body section, so pairs never cross a seam."""
    runs = []
    for index, bar in enumerate(piece.get("bars", [])):
        section = bar.get("section", "")
        if not (section in BODY_SECTIONS or section.startswith("episode")):
            continue
        if (not runs or index != runs[-1][-1] + 1 or
                section != piece["bars"][runs[-1][0]].get("section")):
            runs.append([index])
        else:
            runs[-1].append(index)
    return runs


def _units(piece, width=4):
    units = []
    for run in _body_runs(piece):
      for start in range(0, len(run) - width + 1, width):
        bars = run[start:start + width]
        origin = bars[0] * _meter_beats(piece)
        melody = sorted(
            (n for n in piece.get("notes", [])
             if n.get("role") in MELODY_ROLES and n.get("bar") in bars),
            key=lambda n: (n["beat"], n["pitch"]),
        )
        bass = sorted(
            (n for n in piece.get("notes", [])
             if n.get("role") == "bass" and n.get("bar") in bars),
            key=lambda n: (n["beat"], n["pitch"]),
        )
        roots = tuple(piece["bars"][bar].get("root") for bar in bars)
        downbeats = tuple(
            next((n["pitch"] % 12 for n in bass
                  if n.get("bar") == bar and abs(n["beat"] - bar * _meter_beats(piece)) < .01), None)
            for bar in bars)
        onset = tuple(round(n["beat"] - origin, 4) for n in melody)
        pitches = tuple(n["pitch"] for n in melody)
        intervals = tuple(b - a for a, b in zip(pitches, pitches[1:]))
        relative = tuple(p - pitches[0] for p in pitches) if pitches else ()
        units.append({
            "bars": tuple(bars),
            "section": piece["bars"][bars[0]].get("section"),
            "phrase": piece["bars"][bars[0]].get("phrase"),
            "roots": roots,
            "bass_downbeats": downbeats,
            "bass_pitches": tuple(n["pitch"] for n in bass),
            "melody_onsets": onset,
            "melody_pitches": pitches,
            "melody_intervals": intervals,
            "melody_relative": relative,
            "first_pitch": pitches[0] if pitches else None,
            "last_pitch": pitches[-1] if pitches else None,
            "median_pitch": (sum(pitches) / len(pitches)) if pitches else None,
        })
    return units


def _prefix_similarity(left, right):
    """Similarity of contour/onset prefix, tolerant of transposition."""
    if not left or not right:
        return 0.0
    length = min(len(left), len(right))
    if not length:
        return 0.0
    return sum(a == b for a, b in zip(left[:length], right[:length])) / length


def _pair(left, right):
    # Compare what is emitted at each bar's downbeat.  Chord/root metadata can
    # remain stable while an inversion or realized bass changes.
    same_bass = left["bass_downbeats"] == right["bass_downbeats"]
    rhythm_similarity = _prefix_similarity(left["melody_onsets"], right["melody_onsets"])
    contour_similarity = _prefix_similarity(left["melody_intervals"], right["melody_intervals"])
    common = min(len(left["melody_relative"]), len(right["melody_relative"]))
    pitch_similarity = (sum(a == b for a, b in zip(left["melody_relative"], right["melody_relative"])) /
                        common if common else 0.0)
    # A retained rhythmic sentence with a recognizable subset of pitches is
    # familiar even when harmony fitting changes several contour intervals.
    familiar = rhythm_similarity >= 0.5 and contour_similarity >= 0.5
    changes = sum(a != b for a, b in zip(left["melody_relative"], right["melody_relative"]))
    changes += abs(len(left["melody_relative"]) - len(right["melody_relative"]))
    onset_matches = sum(a == b for a, b in zip(left["melody_onsets"], right["melody_onsets"]))
    common_notes = min(len(left["melody_onsets"]), len(right["melody_onsets"]))
    return {
        "left_bars": left["bars"], "right_bars": right["bars"],
        "same_bass_cycle": same_bass,
        "bass_downbeats_left": left["bass_downbeats"],
        "bass_downbeats_right": right["bass_downbeats"],
        "metadata_roots_left": left["roots"], "metadata_roots_right": right["roots"],
        "rhythm_similarity": round(rhythm_similarity, 3),
        "contour_similarity": round(contour_similarity, 3),
        "pitch_similarity": round(pitch_similarity, 3),
        "familiar_melody": familiar, "relative_pitch_changes": changes,
        "melody_note_counts": (len(left["melody_onsets"]), len(right["melody_onsets"])),
        "matching_melody_onsets": onset_matches,
        "common_melody_notes": common_notes,
        # "small" means a modest edit to a retained line, not an absolute
        # musical law; it is surfaced for review and is not a hard failure.
        "small_variant": (common_notes > 0 and
                          left["melody_onsets"] == right["melody_onsets"] and
                          len(left["melody_onsets"]) == len(right["melody_onsets"]) and
                          changes <= 2),
    }


def audit_piece(piece):
    units = _units(piece)
    pairs = [_pair(a, b) for a, b in zip(units, units[1:])
             if a["section"] == b["section"] and
             a["bars"][-1] + 1 == b["bars"][0]]
    changing_bass = [p for p in pairs if not p["same_bass_cycle"]]
    stable_bass = [p for p in pairs if p["same_bass_cycle"]]
    familiar_on_change = [p for p in changing_bass if p["familiar_melody"]]
    stable_small = [p for p in stable_bass if p["small_variant"]]
    pitches = [u["median_pitch"] for u in units if u["median_pitch"] is not None]
    register_gap = (abs(pitches[-1] - pitches[0]) if len(pitches) >= 2 else 0.0)
    phrase_jumps = []
    by_phrase = {}
    for note in piece.get("notes", []):
        if note.get("role") == "motif" and note.get("bar", -1) < len(piece.get("bars", [])):
            by_phrase.setdefault(piece["bars"][note["bar"]].get("phrase"), []).append(note)
    for phrase, notes in by_phrase.items():
        notes.sort(key=lambda n: (n["beat"], n["pitch"]))
        leaps = [abs(b["pitch"] - a["pitch"]) for a, b in zip(notes, notes[1:])]
        if leaps:
            phrase_jumps.append({"phrase": phrase, "largest_adjacent_leap": max(leaps),
                                 "octave_or_larger_leaps": sum(x >= 12 for x in leaps),
                                 "first_last_gap": abs(notes[-1]["pitch"] - notes[0]["pitch"])})
    # A two-octave jump in the body is a useful review signal.  Smaller arcs
    # are allowed because register can be an intentional development axis.
    failures = []
    if changing_bass and not familiar_on_change:
        failures.append("no familiar melody across a changing bass cycle")
    return {
        "unit_width_bars": 4,
        "units": units,
        "pairs": pairs,
        "changing_bass_pairs": len(changing_bass),
        "familiar_melody_on_bass_change": len(familiar_on_change),
        "stable_bass_pairs": len(stable_bass),
        "small_variants_on_stable_bass": len(stable_small),
        "head_median_pitch": pitches[0] if pitches else None,
        "tail_median_pitch": pitches[-1] if pitches else None,
        "body_register_travel": round(register_gap, 3),
        "phrase_register_jumps": phrase_jumps,
        "register_warning": register_gap > 24.0,
        "failures": failures,
        "passed": not failures,
    }


def _load_archive(path):
    data = json.loads(Path(path).read_text())
    return data.get("piece", data)


ARCHIVES = (
    Path.home() / "Library/Application Support/Piano Player/Pieces/3b68984f34aafcdb75709209.json",
    Path.home() / "Library/Application Support/Piano Player/Pieces/29f1d38f6915630618bac75b.json",
)


def audit_corpus():
    rows = []
    for style in STYLES:
        for blueprint in ("developmental_arch", "refrain"):
            for meter in ("4/4", "3/4", "12/8"):
                for seed in (0, 139, 310):
                    piece = compose(seed, 48, style=style, blueprint=blueprint, meter=meter,
                                    coherence=1.0)
                    result = audit_piece(piece)
                    rows.append({"style": style, "blueprint": blueprint, "meter": meter,
                                 "seed": seed, "result": result})
    for path in ARCHIVES:
        if path.exists():
            result = audit_piece(_load_archive(path))
            rows.append({"archive": path.stem, "result": result})
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    rows = audit_corpus()
    if args.json:
        print(json.dumps(rows, indent=2, default=list))
    else:
        for row in rows:
            label = row.get("archive") or f"{row['style']} {row['blueprint']} {row['meter']} seed={row['seed']}"
            result = row["result"]
            print(label, "units", len(result["units"]),
                  "change-bass/familiar", result["changing_bass_pairs"], "/",
                  result["familiar_melody_on_bass_change"],
                  "register-travel", result["body_register_travel"],
                  "failures", result["failures"])


if __name__ == "__main__":
    main()
