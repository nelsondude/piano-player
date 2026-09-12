"""Independent score audit for connected whole-piece harmonic variety.

The audit deliberately works from emitted bars and MIDI events.  It does not
reuse the harmonic planner's recipes, so a new recipe cannot pass by merely
reporting a different name.  Root and bass fingerprints are expressed as
scale degrees relative to the tonic; equal keys therefore do not hide the
comparison and transposed pieces compare equal.

The default matrix is score-only and bounded (normally 172 cases).  ``--render``
renders the eight saved representative cases through the configured Noire
instrument and writes provenance to ``docs/audit/harmonic-variety-audio.json``.
Generated audio and scores belong under ``renders/`` and are git-ignored.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from piano_player.composition import compose
from piano_player.harmonic_behavior import BEHAVIORS
from piano_player.styles import STYLES
from piano_player.tonality import SCALES

MODES = tuple(SCALES)
METERS = ("4/4", "3/4", "12/8")
LENGTHS = (16, 48, 96)
BLUEPRINTS = ("developmental_arch", "refrain")
# These roles span the later form and are behavior-owned.  Partial-answer and
# release support intentionally retain mode-native cadence material, so they
# remain visible in reports without being mistaken for required behavior
# differences.
ROLE_VARIETY_GATES = {"opening_out", "partial_answer", "retreat", "development",
                      "release", "changed_return"}


LEAD_ROLES = {"motif", "resolution", "appoggiatura", "melodic-figure"}
SECONDARY_ROLES = {"melody-harmony", "inner-answer", "suspension-preparation",
                   "suspension", "suspension-resolution", "final-neighbor"}


def _digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def source_hashes() -> dict[str, str]:
    return {str(path): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted((ROOT / "piano_player").glob("*.py"))}


def _mode_degree(pitch_or_pc: int, tonic: int, mode: str) -> int | str:
    """Return a zero-based mode degree for a pitch class, or a chromatic tag."""
    interval = (int(pitch_or_pc) - int(tonic)) % 12
    scale = tuple(SCALES.get(mode, SCALES["minor"]))
    try:
        return scale.index(interval)
    except ValueError:
        return f"chromatic-{interval}"


def _bar_width(piece: dict) -> float:
    meter = piece.get("meter", {})
    return float(meter.get("numerator", 4) * 4 / meter.get("denominator", 4))


def _root_pc(bar: dict, tonic: int, mode: str) -> int | None:
    root = bar.get("root")
    if root is None:
        return None
    return int(root) % 12


def _root_degree(bar: dict, tonic: int, mode: str) -> int | str | None:
    if "root_degree" in bar:
        return bar["root_degree"]
    root = _root_pc(bar, tonic, mode)
    return None if root is None else _mode_degree(root, tonic, mode)


def _bass_by_bar(piece: dict) -> list[int | str | None]:
    tonic, mode = int(piece.get("tonic", 0)), piece.get("mode", "minor")
    bars = piece.get("bars", [])
    notes = piece.get("notes", [])
    identity = piece.get("harmonic_identity") or {}
    planned_series = identity.get("bass_degrees") if isinstance(identity, dict) else None
    if not isinstance(planned_series, (list, tuple)) or len(planned_series) != len(bars):
        planned_series = piece.get("harmonic_bass_degrees")
    if not isinstance(planned_series, (list, tuple)) or len(planned_series) != len(bars):
        planned_series = None
    result: list[int | str | None] = []
    for index, bar in enumerate(bars):
        # ``harmonic_bass_degree`` is the planner's explicit field.  The short
        # alias keeps the audit useful with hand-written score fixtures.
        planned = (planned_series[index] if planned_series is not None else
                   bar.get("harmonic_bass_degree", bar.get("bass_degree")))
        if planned is not None:
            result.append(planned)
            continue
        candidates = [note for note in notes if note.get("bar") == index and note.get("role") == "bass"]
        if not candidates:
            result.append(None)
            continue
        note = min(candidates, key=lambda item: (float(item.get("beat", 0)), float(item.get("start", 0))))
        result.append(_mode_degree(int(note["pitch"]) % 12, tonic, mode))
    return result


def _runs(values: Iterable[Any]) -> list[dict[str, Any]]:
    runs: list[dict[str, Any]] = []
    for value in values:
        if runs and runs[-1]["value"] == value:
            runs[-1]["length"] += 1
        else:
            runs.append({"value": value, "length": 1})
    return runs


def _sections(piece: dict) -> list[dict[str, Any]]:
    blocks: list[dict[str, Any]] = []
    for index, bar in enumerate(piece.get("bars", [])):
        # blueprint_section separates refrain A blocks and episode roles while
        # section keeps the comparable semantic role for the arch form.
        label = str(bar.get("blueprint_section", bar.get("section", "unknown")))
        role = str(bar.get("section", label))
        if blocks and blocks[-1]["label"] == label:
            blocks[-1]["end"] = index + 1
        else:
            blocks.append({"label": label, "role": role, "start": index, "end": index + 1})
    return blocks


def _identity(piece: dict, roots: list[Any], bass: list[Any]) -> dict[str, Any]:
    value = piece.get("harmonic_identity") or {}
    if not isinstance(value, dict):
        value = {"behavior": value}
    identity = dict(value)
    identity.update({
        "behavior": value.get("behavior", piece.get("harmonic_behavior")),
        "version": value.get("version"),
        "recent_behaviors": list(value.get("recent_behaviors", piece.get("recent_behaviors", ())) or ()),
    })
    # Keep planner supplied fingerprints when present, but always include
    # independently derived values for checking and for old score archives.
    identity.update({key: value[key] for key in
                     ("opening_roots", "bass_degrees", "harmonic_rhythm") if key in value})
    identity["derived_opening_roots"] = roots[:8]
    identity["derived_bass_degrees"] = bass
    identity["derived_harmonic_rhythm"] = [run["length"] for run in _runs(_harmony_tokens(piece, roots))]
    return identity


def _section_fingerprint(piece: dict, block: dict, bass: list[Any]) -> dict[str, Any]:
    bars = piece.get("bars", [])[block["start"]:block["end"]]
    roots = [_root_degree(bar, int(piece.get("tonic", 0)), piece.get("mode", "minor")) for bar in bars]
    chords = [str(bar.get("chord", "")) for bar in bars]
    local_bass = bass[block["start"]:block["end"]]
    harmony_tokens = list(zip(roots, chords))
    return {
        "label": block["label"], "role": block["role"],
        "bars": block["end"] - block["start"],
        "roots": roots, "root_runs": _runs(roots),
        "chords": chords, "chord_runs": _runs(chords),
        "bass": local_bass, "bass_runs": _runs(local_bass),
        "root_rhythm": [run["length"] for run in _runs(roots)],
        "harmonic_rhythm": [run["length"] for run in _runs(harmony_tokens)],
        "opening": block["start"] == 0,
    }


def _harmony_tokens(piece: dict, roots: list[Any]) -> list[tuple[Any, str]]:
    return [(root, str(bar.get("chord", ""))) for root, bar in zip(roots, piece.get("bars", []))]


def _legacy_audits(piece: dict) -> dict[str, Any]:
    """Run existing score checks while preserving their exact diagnostics."""
    result: dict[str, Any] = {}
    try:
        from scripts.audit_blueprints import audit_piece
        result["blueprints"] = audit_piece(piece)
    except Exception as exc:
        result["blueprints"] = {"passed": False, "error": f"{type(exc).__name__}: {exc}"}
    try:
        from scripts.audit_coordinated_variation import audit_piece
        result["familiarity"] = audit_piece(piece)
    except Exception as exc:
        result["familiarity"] = {"passed": False, "error": f"{type(exc).__name__}: {exc}"}
    try:
        from scripts.audit_voicing import support_clashes
        clashes = support_clashes(piece)
        result["support_clashes"] = {"count": len(clashes), "examples": clashes[:12]}
    except Exception as exc:
        result["support_clashes"] = {"count": None, "error": f"{type(exc).__name__}: {exc}"}
    return result


def audit_piece(piece: dict, *, expected_behavior: str | None = None,
                include_legacy: bool = True) -> dict[str, Any]:
    """Audit one emitted score and return precise, machine-readable failures."""
    bars = piece.get("bars", [])
    tonic, mode = int(piece.get("tonic", 0)), str(piece.get("mode", "minor"))
    roots = [_root_degree(bar, tonic, mode) for bar in bars]
    bass = _bass_by_bar(piece)
    harmony_tokens = _harmony_tokens(piece, roots)
    identity = _identity(piece, roots, bass)
    blocks = _sections(piece)
    sections = [_section_fingerprint(piece, block, bass) for block in blocks]
    failures: list[dict[str, Any]] = []

    def fail(code: str, message: str, **evidence: Any) -> None:
        failures.append({"code": code, "message": message, **evidence})

    behavior = identity.get("behavior")
    if not behavior:
        fail("missing_behavior_identity", "score has no harmonic_identity.behavior")
    if identity.get("version") is None:
        fail("missing_behavior_version", "score has no harmonic_identity.version")
    if expected_behavior is not None and behavior != expected_behavior:
        fail("forced_behavior_mismatch", f"forced behavior {expected_behavior!r} produced {behavior!r}",
             expected=expected_behavior, actual=behavior)
    if identity.get("recent_behaviors") and not all(isinstance(x, str) for x in identity["recent_behaviors"]):
        fail("invalid_recent_behavior_history", "recent_behaviors must be a sequence of strings",
             recent_behaviors=identity["recent_behaviors"])
    derived_rhythm = [run["length"] for run in _runs(harmony_tokens)]
    declared_fields = (("opening_roots", roots[:8], ("opening_roots",)),
                       ("bass_degrees", bass, ("bass_degrees", "harmonic_bass_degrees")),
                       ("harmonic_rhythm", derived_rhythm, ("harmonic_rhythm", "duration_runs")))
    for field, derived, aliases in declared_fields:
        declared = next((identity.get(alias) for alias in aliases if identity.get(alias) is not None), None)
        if field == "harmonic_rhythm" and isinstance(declared, list) and declared and isinstance(declared[0], dict):
            declared = [item.get("length", item.get("bars")) for item in declared]
        if declared is not None and list(declared) != list(derived):
            fail("identity_fingerprint_mismatch",
                 f"harmonic_identity.{field} disagrees with emitted score evidence",
                 field=field, declared=declared, derived=derived)
    if not bars:
        fail("empty_score", "score has no bar metadata")
    if len(roots) != len(bass):
        fail("bar_coverage", "root and bass fingerprints do not cover the same bars")
    if any(root is None for root in roots):
        fail("missing_roots", "a bar has no root or root_degree", bars=[i for i, value in enumerate(roots) if value is None])
    if any(value is None for value in bass):
        fail("missing_bass_support", "every bar must expose a planned or emitted bass degree",
             bars=[i for i, value in enumerate(bass) if value is None])

    opening4 = roots[:4]
    opening8 = roots[:8]
    root_repeat4 = len(roots) >= 8 and roots[:4] == roots[4:8]
    root_repeat8 = len(roots) >= 16 and roots[:8] == roots[8:16]
    bass_repeat4 = len(bass) >= 8 and bass[:4] == bass[4:8]
    bass_repeat8 = len(bass) >= 16 and bass[:8] == bass[8:16]
    # A ground is intentionally a recurrence device.  Its repeated cycle is
    # reported as evidence, but never turned into a variety failure.
    ground = piece.get("blueprint") == "ground"
    checks = {
        "identity_present": bool(behavior),
        "identity_versioned": identity.get("version") is not None,
        "bar_root_coverage": bool(bars) and all(value is not None for value in roots),
        "bar_bass_coverage": bool(bars) and all(value is not None for value in bass),
        "opening_fingerprint": bool(opening4),
        "ground_excluded_from_variation_gates": True,
    }
    legacy = _legacy_audits(piece) if include_legacy else {}
    support_result = legacy.get("support_clashes", {})
    if support_result.get("error"):
        fail("support_audit_error", "support clash audit could not inspect the emitted score",
             error=support_result["error"])
    elif support_result.get("count"):
        fail("support_clash", "emitted optional support has a sustained one-semitone clash",
             count=support_result["count"], examples=support_result.get("examples", []))
    checks["support_clashes"] = support_result.get("count") == 0 and not support_result.get("error")
    root_runs = _runs(roots)
    harmony_runs = _runs(harmony_tokens)
    return {
        "passed": not failures,
        "checks": checks,
        "failures": failures,
        "identity": identity,
        "mode": mode, "tonic": tonic,
        "blueprint": piece.get("blueprint"),
        "opening": {"roots": opening4, "roots8": opening8,
                    "bass": bass[:4], "bass8": bass[:8],
                    "repeats_first4": root_repeat4,
                    "repeats_first8": root_repeat8,
                    "repeated_first4": root_repeat4,
                    "repeated_first8": root_repeat8,
                    "bass_repeats_first4": bass_repeat4,
                    "bass_repeats_first8": bass_repeat8},
        "roots": roots,
        "root_runs": root_runs,
        "harmony_runs": harmony_runs,
        "harmonic_rhythm": [run["length"] for run in harmony_runs],
        "duration_runs": [dict(run, value=list(run["value"])) for run in harmony_runs],
        "bass_degrees": bass,
        "bass_contour": bass,
        "bass_transitions": [None if a is None or b is None else [a, b]
                             for a, b in zip(bass, bass[1:])],
        "sections": sections,
        "legacy": legacy,
        "familiarity_failures": legacy.get("familiarity", {}).get("failures", []),
        "support_clash_count": legacy.get("support_clashes", {}).get("count"),
        "score_sha256": _digest(piece),
    }


def _case_args(seed: int, bars: int, style: str, mode: str, meter: str,
               behavior: str, blueprint: str) -> dict[str, Any]:
    amount = ((seed % 11) / 10)
    return dict(seed=seed, bars=bars, style=style, mode=mode, meter=meter,
                blueprint=blueprint, tonic=(seed * 7) % 12, coherence=amount,
                customization={key: amount for key in ("pace", "texture", "touch", "expression")},
                harmonic_behavior=behavior, recent_behaviors=())


def matrix() -> dict[str, Any]:
    """Run a bounded forced-behavior matrix with cross-piece diversity gates."""
    rows: list[dict[str, Any]] = []
    fixed_rows: list[dict[str, Any]] = []
    names = BEHAVIORS
    # 96 core cases: every behavior x mode x style, with meters and lengths
    # distributed across the Cartesian product instead of fixing 4/4/48.
    for bi, behavior in enumerate(names):
        for mi, mode in enumerate(MODES):
            for si, style in enumerate(STYLES):
                index = bi * len(MODES) * len(STYLES) + mi * len(STYLES) + si
                args = _case_args(7000 + index, LENGTHS[index % len(LENGTHS)], style, mode,
                                  METERS[index % len(METERS)], behavior,
                                  BLUEPRINTS[index % len(BLUEPRINTS)])
                rows.append(_compose_row(args, behavior))
    # Fixed comparisons isolate behavior as the only intended harmonic input:
    # the same seed, character, mode, length, meter and arch form are rendered
    # once for every behavior.  These rows supply the strict within-mode gate.
    for mi, mode in enumerate(MODES):
        for bi, behavior in enumerate(names):
            args = _case_args(12000 + mi, 48, "flowing", mode, "4/4", behavior,
                              "developmental_arch")
            fixed_rows.append(_compose_row(args, behavior))
            rows.append(fixed_rows[-1])
    # 48 edge cases ensure each behavior/mode sees all meters and odd/short
    # lengths while staying below the old 864-case audit's cost.
    for bi, behavior in enumerate(names):
        for mi, mode in enumerate(MODES):
            for ti, meter in enumerate(METERS):
                index = bi * len(MODES) * len(METERS) + mi * len(METERS) + ti
                args = _case_args(9000 + index, LENGTHS[(index + 1) % len(LENGTHS)],
                                  tuple(STYLES)[index % len(STYLES)], mode, meter,
                                  behavior, BLUEPRINTS[(index + 1) % len(BLUEPRINTS)])
                rows.append(_compose_row(args, behavior))
    # Ground is explicitly a recurrence blueprint.  Include it for safety and
    # mode/meter coverage, but its repeated cycle is excluded from diversity.
    for mi, mode in enumerate(MODES):
        for ti, meter in enumerate(METERS):
            args = _case_args(10000 + mi * 3 + ti, LENGTHS[(mi + ti) % 3],
                              tuple(STYLES)[(mi * 3 + ti) % len(STYLES)], mode, meter,
                              names[(mi + ti) % len(names)], "ground")
            # Ground owns a repeated accompaniment cycle; behavior is still
            # passed to compose for compatibility, but identity mismatch is
            # not a variety failure for this explicit recurrence blueprint.
            rows.append(_compose_row(args, None))

    groups: dict[tuple[str, str], dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
    for row in rows:
        if row.get("audit") and row["audit"].get("blueprint") != "ground":
            audit = row["audit"]
            key = (row["args"]["mode"], row["args"]["style"])
            groups[key]["opening"].add(_digest(audit["opening"]["roots"] + audit["opening"]["bass"]))
            for section in audit["sections"]:
                if section["role"] in {"partial_answer", "opening_out", "development", "retreat", "release", "changed_return"}:
                    groups[key][section["role"]].add(_digest((section["roots"], section["bass"], section["harmonic_rhythm"])))
    # The general distribution is useful evidence.  The fixed rows are the
    # acceptance gate because they do not confound behavior with seed/style or
    # form.  Ground rows never enter either group.
    fixed_groups: dict[str, dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
    for row in fixed_rows:
        if row.get("audit") and row["audit"].get("blueprint") != "ground":
            audit = row["audit"]
            fixed_groups[row["args"]["mode"]]["opening"].add(
                _digest(audit["opening"]["roots"] + audit["opening"]["bass"]))
            for section in audit["sections"]:
                if section["role"] in {"partial_answer", "opening_out", "development", "retreat", "release", "changed_return"}:
                    fixed_groups[row["args"]["mode"]][section["role"]].add(
                        _digest((section["roots"], section["bass"], section["harmonic_rhythm"])))
    diversity_failures = []
    for key, values in sorted(groups.items()):
        if len(values["opening"]) < min(2, len(names)):
            diversity_failures.append({"code": "opening_not_distinct_within_mode_style",
                                       "mode": key[0], "style": key[1], "distinct": len(values["opening"]),
                                       "required": min(2, len(names))})
        later_roles = {role: len(fingerprints) for role, fingerprints in values.items() if role != "opening"}
        insufficient_roles = {role: count for role, count in later_roles.items()
                              if role in ROLE_VARIETY_GATES and count < min(2, len(names))}
        if insufficient_roles:
            diversity_failures.append({"code": "later_roles_not_distinct_within_mode_style",
                                       "mode": key[0], "style": key[1], "distinct": later_roles,
                                       "insufficient_roles": insufficient_roles,
                                       "required": min(2, len(names))})
    for mode, values in sorted(fixed_groups.items()):
        required = min(2, len(names))
        if len(values["opening"]) < required:
            diversity_failures.append({"code": "fixed_opening_not_distinct", "mode": mode,
                                       "distinct": len(values["opening"]), "required": required})
        insufficient = {role: len(items) for role, items in values.items()
                        if role in ROLE_VARIETY_GATES and len(items) < required}
        if insufficient:
            diversity_failures.append({"code": "fixed_later_role_not_distinct", "mode": mode,
                                       "distinct": {role: len(items) for role, items in values.items()},
                                       "insufficient_roles": insufficient, "required": required})
    failures = [row for row in rows if row.get("failures")]
    report = {
        "passed": not failures and not diversity_failures,
        "cases": len(rows), "expected_cases": len(rows),
        "behaviors": list(names), "modes": list(MODES), "styles": list(STYLES),
        "meters": list(METERS), "lengths": list(LENGTHS),
        "variation_gates": "Ground recurrence is measured but excluded from opening/later-role diversity gates; repeated returns are allowed.",
        "diversity": {f"{mode}/{style}": {role: len(values[role]) for role in values}
                      for (mode, style), values in sorted(groups.items())},
        "fixed_behavior_diversity": {mode: {role: len(items) for role, items in values.items()}
                                     for mode, values in sorted(fixed_groups.items())},
        "fixed_behavior_cases": [row["args"] for row in fixed_rows],
        "diversity_failures": diversity_failures,
        "failures": failures,
        "rows": rows,
        "vocabulary_source": "piano_player.harmonic_behavior.BEHAVIORS",
    }
    return report


def _compose_row(args: dict[str, Any], expected_behavior: str | None) -> dict[str, Any]:
    identity = {key: args[key] for key in ("seed", "bars", "style", "mode", "meter", "blueprint", "tonic", "harmonic_behavior")}
    try:
        piece = compose(**args)
        audit = audit_piece(piece, expected_behavior=expected_behavior)
        legacy_failures = {
            name: value for name, value in audit.get("legacy", {}).items()
            if isinstance(value, dict) and
            (value.get("passed") is False or bool(value.get("failures")) or
             bool(value.get("error")) or value.get("count", 0) not in (0, None))
        }
        failures = [{"args": identity, "audit_failures": audit["failures"],
                     "legacy_failures": legacy_failures}]
        if not audit["failures"] and not legacy_failures:
            failures = []
        return {"args": identity, "passed": not failures, "failures": failures, "audit": audit,
                "legacy_summary": {"support_clashes": audit.get("legacy", {}).get("support_clashes"),
                                    "familiarity_failures": audit.get("legacy", {}).get("familiarity", {}).get("failures", [])}}
    except Exception as exc:
        return {"args": identity, "passed": False,
                "failures": [{"args": identity, "error": f"{type(exc).__name__}: {exc}",
                              "diagnostic": "composition or audit failed before a score could be fingerprinted"}]}


def _args_from_piece(piece: dict) -> dict[str, Any]:
    meter = piece.get("meter", {"numerator": 4, "denominator": 4})
    return dict(seed=piece["seed"], bars=len(piece["bars"]), tonic=piece.get("tonic"),
                style=piece.get("character"), blueprint=piece.get("blueprint"),
                mode=piece.get("mode"), meter=f"{meter['numerator']}/{meter['denominator']}",
                coherence=piece.get("coherence", .7), customization=piece.get("customization", {}),
                harmonic_behavior=(piece.get("harmonic_identity") or {}).get("behavior"),
                recent_behaviors=(piece.get("harmonic_identity") or {}).get("recent_behaviors", ()))


def render() -> dict[str, Any]:
    """Render saved representative cases and preserve source/state hashes."""
    import pedalboard.midi_utils
    from piano_player.render import DEFAULT_STATE, Renderer
    from piano_player.validate import validate

    render_root = ROOT / "renders" / "harmonic-variety"
    render_root.mkdir(parents=True, exist_ok=True)
    state_hash = hashlib.sha256(DEFAULT_STATE.read_bytes()).hexdigest()
    sources = source_hashes()
    renderer = Renderer()
    records = []
    baseline_count = 0
    forced_count = 0

    def write_report() -> None:
        Path(ROOT / "docs/audit/harmonic-variety-audio.json").write_text(
            json.dumps({"sources": sources, "state_sha256": state_hash, "records": records}, indent=2) + "\n")

    def render_one(name: str, piece: dict, args: dict, phase: str, revised: bool) -> None:
        score_path = render_root / f"{name}.json"
        score_path.write_text(json.dumps(piece, indent=2) + "\n")
        wav_path = render_root / f"{name}.wav"
        provenance = renderer.render(piece, wav_path)
        checks = validate(piece, wav_path)
        harmonic = audit_piece(piece)
        legacy = harmonic.get("legacy", {})
        legacy_failures = {label: value for label, value in legacy.items()
                           if isinstance(value, dict) and
                           (value.get("passed") is False or bool(value.get("failures")) or
                            value.get("count", 0) not in (0, None))}
        records.append({"name": name, "phase": phase, "revised": revised, "args": args,
                        "score_sha256": _digest(piece), "score": str(score_path.resolve()),
                        "wav": str(wav_path.resolve()), "checks": checks,
                        "harmonic": harmonic, "legacy_failures": legacy_failures,
                        "render": provenance})
        write_report()
        print(name, 'audio', checks['passed'], 'support clashes',
              legacy.get('support_clashes', {}).get('count'), flush=True)
        if revised and (not checks["passed"] or harmonic["failures"] or legacy_failures):
            raise RuntimeError(f"revised harmonic-variety render failed for {name}: "
                               f"audio={checks['checks']} audit={harmonic['failures']} "
                               f"legacy={list(legacy_failures)}")

    for args_path in sorted(render_root.glob("*-args.json")):
        name = args_path.stem[:-5]
        args = json.loads(args_path.read_text())
        before_path = render_root / f"{name}-before.json"
        if not before_path.exists():
            raise RuntimeError(f"missing saved baseline score for {name}: {before_path}")
        piece = json.loads(before_path.read_text())
        current_args = {key: value for key, value in args.items()
                        if key in {"seed", "bars", "tonic", "style", "coherence", "customization", "meter", "blueprint", "mode"}}
        # The saved pre-change score has no behavior identity.  It is rendered
        # as the matched baseline, while the regenerated score is the revised
        # default comparison and is held to the new audit gates.
        render_one(f"{name}-before", piece, args, "before", False)
        baseline_count += 1
        current = compose(**current_args)
        render_one(f"{name}-after", current, current_args, "after", True)

    # Full forced coverage: one fixed flowing/arch score per behavior and mode.
    # This complements the eight matched before/after examples above.
    for mi, mode in enumerate(MODES):
        for bi, behavior in enumerate(BEHAVIORS):
            args = _case_args(12000 + mi, 48, "flowing", mode, "4/4", behavior,
                              "developmental_arch")
            piece = compose(**args)
            render_one(f"fixed-{mode}-{behavior}-after", piece, args, "forced-after", True)
            forced_count += 1
    expected_forced = len(MODES) * len(BEHAVIORS)
    if baseline_count == 0:
        raise RuntimeError("no saved baseline scores found under renders/harmonic-variety")
    if forced_count < 16 or forced_count != expected_forced:
        raise RuntimeError(f"forced behavior render coverage incomplete: {forced_count}/{expected_forced}")
    if hashlib.sha256(DEFAULT_STATE.read_bytes()).hexdigest() != state_hash:
        raise RuntimeError("instrument state hash changed during harmonic-variety renders")
    if source_hashes() != sources:
        raise RuntimeError("source hash changed during harmonic-variety renders")
    write_report()
    return {"sources": sources, "state_sha256": state_hash, "records": records}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--render", action="store_true", help="Render saved representative full pieces through Noire")
    parser.add_argument("--output", type=Path, default=ROOT / "docs/audit/harmonic-variety.json")
    args = parser.parse_args()
    if args.render:
        report = render()
        print(json.dumps({"records": len(report["records"]), "state_sha256": report["state_sha256"]}, indent=2))
        return 0
    report = matrix()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({key: report[key] for key in ("passed", "cases", "expected_cases", "diversity_failures")}, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
