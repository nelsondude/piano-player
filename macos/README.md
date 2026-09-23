# Native player

`PianoPlayer.swift` owns the native window, preferences and a direct Foundation.Process child. It launches the deployed Python environment without a shell or uv wrapper. The UI never hosts the plugin. Only stdout lines prefixed `PLAYER_EVENT ` are parsed; NI diagnostics cannot become commands.

`piano_player.desktop` loads the instrument on the main thread and shows its editor there. One worker processes 2048-frame MIDI/audio blocks and writes to sounddevice; one bounded composition executor prepares the next score ahead of its boundary. A stdin reader handles commands, volume and editor-close requests while the main thread is inside the plugin's event loop. The score cache is independent of instrument state, so editing a patch never reuses stale recorded audio.

Editor visibility is independent of transport state. Play works with the editor open, Stop leaves it open, and Close instrument saves without stopping playback. State snapshots synchronize between audio blocks. Plugin processing uses reset=False throughout to preserve the editor and release tails. Stop sends pedal-up/all-notes-off, fades briefly, then sends all-sound-off. The next related-key piece begins after 1.25 seconds of decay; plugin voices carry naturally rather than mixing two pre-rendered WAVs.

Commands: play/prepare with style, coherence and customization; pause/resume; seek with an absolute seconds value; stop; volume with value 0–1; editor; close_editor; quit. Events always contain state (idle/loading/playing/paused/stopping/error) and editor_open. Transport events include the current position and piece metadata. A playing event follows the first successful device write of each piece. Pause releases sounding notes but retains the score and frame-accurate playhead; resume and seek reconstruct pedal and held-note state. Stop discards the score. EOF terminates the engine. Generation tokens discard superseded transport requests.

For the fast debug loop: `uv run python -m unittest discover -s tests -q`, `uv run python -m scripts.desktop_probe` (brief low-volume playback/latency), and `uv run python -m scripts.verify_live` (ten full captured real audio renders with native editor open). CLI `./play render/verify` remains the independent offline audio gate. Logs under ~/Library/Logs/Piano Player include composition settings, first audio, six-second live health and end-of-piece process maxima.

Aurora, Orbit, and Kaleidoscope rendering live in `AuroraRenderer.swift`. An `NSViewRepresentable` embeds
an `MTKView`; its display-paced loop is independent of transport and SwiftUI
body updates. Metal generates ribbons, orbital paths, a depth-tested, lit kaleidoscope tunnel from
small parameter arrays in a single render pass. Pipelines are cached, and GPU
work is bounded to three frames in flight without blocking the UI. Visible
idle/paused views keep flowing; Reduce Motion and window occlusion stop the
continuous loop. `PerformanceVisualState` keeps note events out of root UI
observation. Visualizer selection remains in `PianoPlayer.swift`.

`uv run python scripts/visualizer_perf.py --output .local/aurora-frames.json`
runs a silent native replay through the actual key scheduler and UI. Add
`--paused` or `--immersive` to exercise those modes. Unlike the initial timer-only
probe, it measures Metal drawable presentation timestamps and GPU duration.
Run with `--mode orbit` or `--mode prism` to measure those scenes. Frame telemetry is compiled only into the probe (`VISUALIZER_PERF`). The normal
installed app does not collect these samples. The test needs a visible desktop
and a 60 Hz or faster display for its default 55 FPS budget.
