"""Compact score matrix for the anti-repetition experiments.

This is a score-only regression check.  It exercises every supported style,
blueprint, meter, and explicit mode at four lengths/control settings.  The
recurrence values are descriptive evidence; they are deliberately not
universal novelty requirements because recognizable returns are part of the
three blueprint contracts.

Run with ``.venv/bin/python scripts/verify_repetition_matrix.py``.  No audio
engine is loaded.
"""

from __future__ import annotations

from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys
import argparse

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from piano_player.composition import compose
from piano_player.styles import STYLES
from scripts.audit_blueprints import audit_piece
from scripts.audit_repetition import measure
from scripts.audit_tonality import inspect


MODES = ("minor", "major", "dorian", "mixolydian")
METERS = ("4/4", "3/4", "12/8")
BLUEPRINTS = ("developmental_arch", "refrain", "ground")

# Each profile has its own seed and tonic, so a passing matrix cannot depend on
# one accidental RNG stream or one pitch class.  The controls are intentionally
# named rather than inferred from length in the report.
PROFILES = (
    {"name": "short16", "bars": 16, "coherence": 0.0, "texture": 0.0,
     "seed": 41, "tonic": 0},
    {"name": "normal48", "bars": 48, "coherence": 0.7, "texture": 0.5,
     "seed": 310, "tonic": 5},
    {"name": "long96", "bars": 96, "coherence": 1.0, "texture": 1.0,
     "seed": 2401, "tonic": 9},
    {"name": "odd49", "bars": 49, "coherence": 0.7, "texture": 0.5,
     "seed": 1703, "tonic": 2},
)


def _controls(amount: float) -> dict[str, float]:
    return {key: amount for key in ("pace", "texture", "touch", "expression")}


def _digest(piece: dict) -> str:
    return hashlib.sha256(json.dumps(piece, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _representative_determinism() -> dict:
    cases = (
        (41, 16, "reverie", "developmental_arch", "4/4", "minor", 0, 0.0),
        (310, 48, "flowing", "refrain", "3/4", "major", 5, 0.7),
        (2401, 96, "driving", "ground", "12/8", "dorian", 9, 1.0),
        (1703, 49, "unfolding", "ground", "4/4", "mixolydian", 2, 0.7),
    )
    rows = []
    for seed, bars, style, blueprint, meter, mode, tonic, coherence in cases:
        kwargs = dict(style=style, blueprint=blueprint, meter=meter, mode=mode,
                      tonic=tonic, coherence=coherence, customization=_controls(coherence))
        first, second = compose(seed, bars, **kwargs), compose(seed, bars, **kwargs)
        a, b = _digest(first), _digest(second)
        rows.append({"seed": seed, "bars": bars, "style": style, "blueprint": blueprint,
                     "meter": meter, "mode": mode, "tonic": tonic, "same": a == b,
                     "sha256": a})
    return {"cases": len(rows), "passed": all(row["same"] for row in rows), "rows": rows}


def _case_key(case: dict) -> tuple:
    return tuple((key, case.get(key)) for key in
                 ("style", "blueprint", "meter", "mode", "seed", "bars", "tonic", "profile"))


def _baseline_comparison(current_failures: list[dict], baseline_path: Path | None = None) -> dict:
    """Classify current failures against a compact baseline report."""
    path = baseline_path or ROOT / "docs/audit/repetition-matrix-baseline.json"
    if not path.exists():
        return {"available": False, "note": f"Baseline report not found at {path}."}
    baseline = json.loads(path.read_text())
    baseline_cases = {_case_key(case) for group in baseline.get("failures", []) for case in group.get("cases", [])}
    current_cases = {_case_key(case) for group in current_failures for case in group.get("cases", [])}
    return {
        "available": True,
        "baseline_cases": sum(len(group.get("cases", [])) for group in baseline.get("failures", [])),
        "preexisting_cases": [dict(key) for key in sorted(baseline_cases, key=repr)],
        "current_regression_cases": [dict(key) for key in sorted(current_cases - baseline_cases, key=repr)],
        "baseline_failures": baseline.get("failures", []),
    }


def run(baseline_path: Path | None = None) -> dict:
    failure_groups = defaultdict(list)
    totals = defaultdict(lambda: {"cases": 0, "passed": 0})
    recurrence = defaultdict(lambda: {"cases": 0, "duplicate_exact": 0,
                                      "duplicate_transposed": 0, "duplicate_rhythm": 0,
                                      "development_pairs": 0, "development_same_pitches": 0,
                                      "development_same_shape": 0, "development_same_rhythm": 0})
    cases = 0
    for style in STYLES:
        for blueprint in BLUEPRINTS:
            for meter in METERS:
                for mode in MODES:
                    for profile in PROFILES:
                        cases += 1
                        args = {"seed": profile["seed"], "bars": profile["bars"],
                                "style": style, "blueprint": blueprint, "meter": meter,
                                "mode": mode, "tonic": profile["tonic"],
                                "coherence": profile["coherence"],
                                "customization": _controls(profile["texture"])}
                        identity = {key: args[key] for key in
                                    ("style", "blueprint", "meter", "mode", "seed", "bars", "tonic")}
                        identity["profile"] = profile["name"]
                        try:
                            piece = compose(**args)
                            structure = audit_piece(piece)
                            tonal = inspect(piece)
                            recurrence_row = measure(piece)
                            passed = bool(structure["passed"] and tonal["passed"])
                            key = (profile["name"], mode)
                            totals[key]["cases"] += 1
                            totals[key]["passed"] += int(passed)
                            rkey = (profile["name"], blueprint)
                            rr = recurrence[rkey]
                            rr["cases"] += 1
                            for source, target in (
                                ("duplicate_exact_phrases", "duplicate_exact"),
                                ("duplicate_transposed_phrases", "duplicate_transposed"),
                                ("duplicate_rhythms", "duplicate_rhythm"),
                                ("development_pairs", "development_pairs"),
                                ("development_same_pitches", "development_same_pitches"),
                                ("development_same_shape", "development_same_shape"),
                                ("development_same_rhythm", "development_same_rhythm"),
                            ):
                                rr[target] += recurrence_row[source]
                            if not passed:
                                failed_structure = tuple(k for k, value in structure["checks"].items() if not value)
                                failed_tonality = tuple(k for k, value in tonal["checks"].items() if not value)
                                failure_groups[("checks", failed_structure, failed_tonality)].append(identity)
                        except Exception as exc:  # preserve exact args for fixes
                            failure_groups[("error", f"{type(exc).__name__}: {exc}", (),)].append(identity)

    determinism = _representative_determinism()
    if not determinism["passed"]:
        failure_groups[("determinism", "representative hash mismatch", (),)].extend(
            {key: row[key] for key in ("seed", "bars", "style", "blueprint", "meter", "mode", "tonic")}
            for row in determinism["rows"] if not row["same"])
    failures = []
    for key, cases_for_failure in failure_groups.items():
        if key[0] == "checks":
            failures.append({"failed_structure": list(key[1]), "failed_tonality": list(key[2]), "cases": cases_for_failure})
        else:
            failures.append({"kind": key[0], "detail": key[1], "cases": cases_for_failure})
    report = {
        "method": "864 explicit score cases: 6 styles x 3 blueprints x 3 meters x 4 modes x 4 profiles.",
        "passed": not failures,
        "cases": cases,
        "expected_cases": 864,
        "profiles": PROFILES,
        "strict_summary": [
            {"profile": profile, "mode": mode, **totals[(profile, mode)]}
            for profile in (item["name"] for item in PROFILES) for mode in MODES
        ],
        "recurrence_summary": [
            {"profile": profile, "blueprint": blueprint, **recurrence[(profile, blueprint)]}
            for profile in (item["name"] for item in PROFILES) for blueprint in BLUEPRINTS
        ],
        "determinism": determinism,
        "baseline_comparison": _baseline_comparison(failures, baseline_path),
        "interpretation": "Structural and tonal checks are regression gates. Recurrence measurements describe literal and transposed returns and do not reject a case; recognizable repetition is intentional in refrain and ground.",
        "baseline_provenance": "Baseline was generated from original .local/repetition-before/composition.py and ideas.py substituted into a temporary copy of piano_player; all other support modules were unchanged.",
        "failures": failures,
    }
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path,
                        help='Optional compact baseline report; defaults to docs/audit/repetition-matrix-baseline.json')
    args = parser.parse_args()
    report = run(args.baseline)
    output = Path("docs/audit/repetition-matrix.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({key: report[key] for key in ("passed", "cases", "expected_cases", "failures")}, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
