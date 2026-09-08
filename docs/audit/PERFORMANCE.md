# Startup and arrangement checkpoint

Baseline on this Mac: Python imports0.096s, Kontakt ready27.854s, first verified64-bar driving piece29.820s from process start, second piece31.637s. The principal cost is plugin initialization, not SwiftUI or Python imports.

The app now prepares on opening: load the instrument and compose/render/check one new piece silently. Play consumes that single prepared piece when its requested character matches. It remains possible to press Play while preparation is running; playback waits for that work instead of repeating it. Stop and character changes invalidate stale requests, and the native app prepares the next first piece after Stop. No permanent song bank, login service or always-running system daemon was added.

A separate instrument timing run measured30.394s initialization:16.178s loading the plugin and14.213s restoring instrument state. Verified rendering thereafter took1.68–1.81s. This is an explicit limit: preparation overlaps the user's time in the window; it does not eliminate cold Kontakt startup.

Three bounded arrangements vary the route/proportions before development while retaining a single apex, release, changed return and tonic coda. Fifty actual Noire renders (ten per character) pass all existing audio/performance gates. Independent review also checked allocation across500 seeds × five styles × seven lengths, with the apex consistently between62.5% and75% through the form. Technical evidence does not claim emotional listening judgment.

Reproduction commands and log locations: ../DEVELOPING.md. Final device/UI timings are appended after verification.

Final real-device probe: preparation32.33s, prepared Play to first successful audio write0.454s, Stop to idle1.682s. Stop silences the writer before the in-flight render finishes; idle latency includes finishing that work. These are one-run timings, not a latency guarantee. Raw results: startup-timings.json.

Final50 tests pass, including cancellation, style-policy matching, stale preparation disposal, audio-open/start failures, unwritable logs, partial render cleanup and musical invariants. Native optimized Swift build succeeded. Computer Use verified silent launch warming with Play enabled, prepared Driving playback, Stop/automatic preparation, switching to Flowing and playing the correct character, and the Help → Show Diagnostics menu. The deployed desktop source matches the tested revision.
