# Song blueprint audit

## Assessment and scope

Three structures are enough for this first library. The existing `arch`, `echo`, and `surge` arrangements are early-route variants of one developmental narrative, not independent blueprints. The strongest next experiment for whole-piece variety is to vary that narrative while retaining the established original theme and performance grammars. This is a structural judgment, not advance evidence of artistic improvement.

A blueprint governs form, recurrence, harmonic pacing, accompaniment policy, register/density trajectory and payoff. A style supplies the realization/performance grammar; a motif supplies seeded thematic material; meter supplies the pulse grid; controls adjust that realization within the blueprint. No exact melody, artist model, reference asset, LLM or alternative piano engine is introduced.

| Blueprint | Form and recurrence | Harmony and accompaniment | Register/density and payoff |
|---|---|---|---|
| `developmental_arch` | Existing question/development/single apex/changed return/coda, including three old arrangements | Existing phrase expansion, intermediate arrivals and dominant preparation; style support grows toward the apex | Existing rise, crest and release; payoff through culmination and homecoming |
| `refrain` | A–B–A–C–A–coda; equal A spans with literal emitted melody returns | Refrain harmony resets; episodes travel; later A support resets to the same pulse grid and harmonic palette | Episodic excursions return to the familiar register; recognition supplies several arrivals without an apex section |
| `ground` | Four-bar harmonic ground repeated under variations; final subtractive close | Actual root bass persists each bar through i–VI–iv–V7 (I–vi–IV–V7 in Reverie); final two bars override the cycle with V7–tonic | Support and melodic register change over repeated cycles; upper layers thin toward the ending |

At 48 bars the refrain is A4–B16–A4–C16–A4–coda4. Short scores retain all functions; odd lengths may contain incomplete phrase/ground units. The closing V7–tonic exception is intentional. Internal `section` values remain realization roles for existing style/meter code; `blueprint_section` and `story.arc` describe the public form. This avoids duplicating the score engine while making structure auditable.

## Compatibility and limitations

Omitted `blueprint` and explicit `developmental_arch` retain the existing structure, notes and seed stream, with the narrow alternate-meter release correction documented below. `auto` uses an isolated seed namespace and is opt-in. Selected blueprint, section identities and policy metadata are persisted; this is an additive JSON schema migration. All 162 pre-edit default scores were compared after removing only those fields; compact pre-edit hashes are also embedded in tests. Native playback retains its existing default; CLI/API expose the new choices, and desktop composition diagnostics record the selected blueprint.

The stricter audit exposed a pre-existing alternate-meter release bug: support notes could remain held across spans greater than16semitones. Example: Flowing seed42,48bars,3/4,bar20, pitches38 and62 overlapped by roughly55ms. A failing emitted-score test confirmed the issue. The final release pass now runs after meter/voicing for legacy alternate meters too. This is an intentional default migration limited to shortening support releases. Against162captured scores,70alternate-meter scores shorten286support notes (maximum shortening.32787s); every other field remains identical after removing additive blueprint metadata. All4/4scores—including the audition—remain unchanged. Evidence: `blueprint-default-migration.json`.

Velocity foreground is an emitted-score proxy (mean lead velocity at least mean support velocity per active bar), not proof of perceptual audibility. Audio RMS/coverage and dynamic correlations likewise do not establish artistic preference. Extreme Texture settings can mask accompaniment contrasts; form, sounded recurrence/ground and final subtraction remain testable independently.

## Reproduction

- `uv run python -m unittest discover -s tests -q`
- `uv run python -m scripts.audit_blueprints --extended --seeds 0 1 42 310 741 2401 --output docs/audit/blueprints.json`
- `uv run python -m scripts.verify_blueprints --reuse`
- `uv run python -m piano_player render --seed 2401 --style flowing --blueprint refrain --output renders/refrain`

The score audit exits nonzero if any applicable check fails. `--reuse` accepts only matching current score JSON and verified audio/state hashes, revalidates the audio, and rerenders changed scores. Generated WAV/MIDI/JSON and blind answer keys remain under ignored `renders/`; instrument state stays private and unchanged.

## Score verification

The full suite passes 104 tests. Focused blueprint tests include deterministic selection/metadata, pre-edit default hashes, 360 new-blueprint cases across styles/meters/lengths/control extremes, full returning-melody checks, and deliberate corruption of sounded melody, harmony, collisions, pedal and foreground. The extended audit records 1,620 cases in `blueprints.json`: All 1,620 cases pass: arch 108/108, refrain 756/756, ground 756/756. The legacy hand-span failures initially found by this matrix are corrected by the documented release migration.

## Real Noire evidence

`blueprint-renders.json` records 18 full renders: all three blueprints × six styles, with every blueprint represented in 4/4, 3/4 and 12/8. Every saved score equals current `compose()` output. All existing audio/performance gates pass: non-silence and onset coverage, expected duration including tail, headroom, velocity variety, structure/dynamics correlation, bounded microtiming, pedal events, pitch/harmony movement and meter. Files are distinct, 107.01–166.96 seconds; peak ≤0.352381; minimum score-energy/lead-velocity correlation 0.653879. Saved Noire state SHA-256 remains `b2474fba56d6ea5f981b58d8e224eb917fd82a5b3531fb46849ba8382ee275d7`, matching the user-confirmed Noire manifest. Kontakt emits its previously observed PresetSlotManager diagnostic; actual audio gates pass.

All18final renders pass the stricter score audit after the release correction. Changed alternate-meter baseline scores were rerendered through the same saved Noire state; the4/4listening sources remain unchanged.

Matched seed2401, Flowing, 4/4, 48-bar emitted-score comparison:

| Blueprint | Harmonic changes | Notes | Velocity range |
|---|---:|---:|---:|
| Developmental arch | 24 | 299 | 41–89 |
| Refrain | 19 | 351 | 41–78 |
| Ground | 47 | 352 | 44–76 |

Counts alone are not the evidence: refrain repeats the complete A melody with its beat pattern at all three entries; ground retains sounded root bass on every bar and the repeating harmonic order until its explicit closing cadence. Ground's matched four-bar note counts rise from28 to48 and fall to7 in the final four bars. These are measurable differences in musical organization, not quality scores.

## Listening gate

Anonymous sets A/B/C use seed2401, Flowing, 4/4, the same key, neutral controls and the same saved Kontakt Noire state. Each set has an eight-bar opening, middle and ending; the ending includes the entire release tail. Boundary fades are 30ms; relative levels are preserved. The anonymous page is `renders/blueprints/blind/index.html`; its answer key is a separate ignored file. The user ranked C>A>B. The verified key is C=developmental_arch, A=ground, B=refrain. This supports retaining the arch default and demonstrates no artistic improvement over it in this matched example. The new forms are optional variety; no broader preference claim follows from one comparison. The subsequent release correction affects only alternate meters, so it does not change the audition.
