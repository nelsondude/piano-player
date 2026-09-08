# Fast improvement loop

Use `uv run python -m unittest discover -s tests` for the fast deterministic gate. It covers musical invariants and desktop lifecycle with controlled streams; it does not prove real audio works.

For a reproducible musical change, use `./play render --seed 310 --style driving` and inspect the score, MIDI, report and real Noire WAV together. Keep the seed, bars and style fixed when comparing revisions. The score records its arrangement so an unexpected musical turn can be traced to its planned section.

`uv run python -m scripts.benchmark --count 10 --seed 7601 --style driving` measures plugin initialization and successive full verified renders, saving JSON beside the audio in `renders/benchmark`. This separates plugin loading from composition/render/validation rather than conflating both with UI latency.

`uv run python -m scripts.desktop_probe` exercises the real desktop protocol and current system audio output at low volume: silent preparation, Play, successful audio writes, Stop and Quit. It writes preparation/Play/Stop timings to `.local/desktop-probe.json`. It plays briefly; close the native player first to avoid loading two copies of Kontakt.

Before shipping composition changes, run `uv run python -m scripts.verify_styles --count 10`, then `uv run python -m scripts.style_listening_samples`. This checks50 actual Noire generations across the five characters and prepares audition clips. Use full pieces to judge pacing and resolution; cropped clips alone can misrepresent an arrival.

Close the app and run `./player` to deploy the current source and open it. The installed app runs its own copy in Application Support; editing this repository does not hot-reload an already-running engine. No state, library or rendered audio belongs in Git.

The app's Show Diagnostics menu opens `~/Library/Logs/Piano Player`. Structured engine events retain bounded local timing/error information and seed/style details for reproduction. Logs describe technical behavior; human listening remains the test of emotional impact.

For phrase-identity changes, run `uv run python -m scripts.verify_coherence`: 170 Noire renders at three Coherence settings plus short/long forms, with final-score phrase evidence and local opening/recall audition pairs. See [Coherence](COHERENCE.md) for fixed-seed comparisons.
