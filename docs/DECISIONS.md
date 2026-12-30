# Decision log

## 2026-12-28 — Backing tracks in stereo, balanced as recorded

- The listener heard piano and backing "in different spaces". Causes, measured on *The Edge of Glory*: the stems were made mono twice; one-pass `loudnorm` flattened the voice (loudness range 6.6 instead of 9.2 LU); only the piano got reverb; and the voice sat 7 dB under the piano, where the recording has it 5 dB over. Nothing removed reverb on purpose, and nothing does now.
- One fixed level can't fix the balance: over 12 songs it was off by -10 to +13 dB. The piano's share of the recording, known from the stems, now sets it for each song.
- Backing tracks stay at 80 kbps, now stereo. Everything up to 16 kHz survives, and 128 kbps would pass the free 1 GB.
- The backing has its own reverb slider, 5% to begin with. Half the piano's reverb was too much on a live recording, which has a room already.
- Piano and backing have separate sliders, and either can be heard alone. The virtual piano's slider is plain volume, so it doesn't change the tone; Felt / Bright does that.
- Pasted YouTube links are handled by a small service on the MacBook, not by an agent with tools, because video texts come from strangers.

## 2026-12-28 — Songs from chaptered videos, singers with piano, and Rousseau

- The `add-music` skill (`.codex/skills/add-music/`) is the one way to add songs from a link, playlist or description. `transcribe/youtube.py` makes one song per chapter, `transcribe/known.py` finds songs already here, and `transcribe/swap.py` moves an entry to another recording, keeping its id, favorites and playlist places.
- Each long video gets its own playlist in the video's order. Songs already in the library are not added twice; the playlist points at the existing version.
- Songs with only a singer and a piano are separated with Becruily's Deux vocal model instead of six stems. A six-stem sample decides which songs qualify. Overlap 2 takes about 4 minutes a song; overlap 8 took about 15, and is what the listener prefers, so it is used since the end of that day. Songs with another instrument are dropped (Olivia Dean's *Carmen* has a bass, Billy Joel's *And So It Goes* a soft pitched layer); applause is not a reason to drop one.
- A job marked `solo` skips separation. Applause on Arabesque No. 1 had been taken for a backing track.
- The listener prefers Rousseau's recordings. Eleven songs by other pianists were swapped for Rousseau's versions, and the nine songs made from files on this Mac now come from YouTube performances.

## 2026-12-28 — The website uses Vite+ for checks, not for building

- `vp check` and `vp test` format, lint and test `web/`. The site stays plain files served as they are: its scripts share one scope and `sw.js` lists them by name, so a Vite build would mean rewriting them as modules and gain little.

## 2026-12-28 — Aria tried and removed

- Aria, a model that continues piano performances, ran on the M1 Max as a third mode in the Mac app and a station on the website. It came out the same day: the listener was not a fan. The code is in commit `c0ff2ea`.

## 2026-09-24 — Make the portable playback runtime independent of build paths

- A recipient's log showed `engine_missing` for the hidden `.venv/bin/python` path. The previous archive carried a virtual environment whose `pyvenv.cfg` named `/Applications/Piano Player.app` on the builder. Replacing that path with an unavailable one in an extracted copy reproduced a Python startup failure, while removing the hidden environment reproduced the app's exact missing-engine check.
- Keep uv's virtual environment only during packaging. Copy its installed packages into the embedded Python's visible `site-packages`, remove `.venv`, and launch that embedded interpreter directly. This keeps plug-ins and user state outside the archive.
- Packaging builds a clean staged app, then unzips the final archive into a fresh directory and verifies the Python executable, confined symlinks, playback imports and strict app signature. A broken old bundle fails this check; the rebuilt bundle passes. The installed app is ad-hoc signed and verified. A bundled-engine desktop protocol probe reached real Kontakt Noire playback, then stopped cleanly. Recipient-side launch still needs confirmation on the other Mac.
- The full suite passes (300 tests). Official uv guidance describes its managed Python distributions as self-contained and portable, while Apple requires Developer ID signing and notarization for smooth public distribution. No signing identity is available on this maintainer Mac; this archive remains ad-hoc signed, with the documented first-launch exception.
- The repository is private, so macOS GitHub Actions minutes could be billed. For v0.1.10, disable the automatic tag build and publish the locally verified archive directly as a GitHub Release. This avoids paid runner usage while retaining a tagged, downloadable artifact for authorized repository users.

## 2026-09-10 — Show the meter currently being heard

- The live transport status now shows the resolved meter from the active piece record, including the concrete value selected by **Auto · Varied**. It remains visible while paused, so it describes the retained playhead rather than the editable preference for a subsequent piece.
- This is a presentation-only change: playback, score generation, persisted meter preference, and history data remain unchanged.

## 2026-09-10 — Automatic meter variety between pieces

- Add a persisted **Auto · Varied** meter choice to the native player. Resolve it independently for each seeded piece, including anticipated continuous-play pieces, while allowing the same meter to recur at a song boundary.
- Weight the deterministic selection toward 4/4 (50%), with 3/4 and 12/8 at 25% each. Keep the saved setting and preparation identity as `auto`, but send only a supported concrete meter into composition and record/display the meter actually heard in history.
- Fixed meter choices remain unchanged. The feature changes no notes, instrument state, or renderer behavior outside scores explicitly requested with automatic meter.

## 2026-09-09 — Responsive native listening layout

- Replace the fixed-width, two-axis scrolling shell with a flexible listening area and independently scrolling 350-point settings sidebar at widths of 860 points or more. Center playback and volume together; scale the keyboard with available width and preserve its proportions. Bound the stage content on large displays.
- Below 860 points, pin transport/status/volume above a vertical scroll area containing the keyboard and settings. Expanding Personalize no longer changes transport sizing. Use a 380 × 520 minimum window and native fullscreen support; there is no horizontal scrolling.
- Built and relaunched `/Applications/Piano Player.app`, the permanent installer destination. Verified actual fullscreen, windowed resizing across the compact breakpoint, scrolling to the instrument controls, and expanded personalization with transport still visible through native UI screenshots and accessibility inspection. Swift compilation succeeds. No audio engine changes were required.

## 2026-09-09 — Native keyboard Dock icon

- The macOS bundle now uses a project-owned `PianoPlayer.icns`, generated at build time from `macos/PianoPlayerIcon.svg`. The design is a dark rounded tile with an ivory keyboard, subtle notation arc, and one warm accent key, so it remains legible in the Dock without copying an instrument brand.
- The installer only rebuilds the `.icns` when the SVG source changes, writes it under the bundle’s Resources directory, and declares `CFBundleIconFile` before ad-hoc signing the app.

## 2026-09-08 — Keep an audible thread through formal retreats

- The recurring silence near 20 seconds was authored into the score, not dropped by live MIDI/audio scheduling. Driving 3/4 seed 1509480177 reproduced it exactly: an eight-bar retreat stopped sounding at 19.65 seconds and had no new sound until 28.99 seconds. The retreat deliberately omitted melody and patterned accompaniment, but an extra bass condition emitted harmony only in its first bar.
- Preserve the melodic breath and zero patterned density, while sounding one quiet bass downbeat in every retreat bar. This makes the section a restrained harmonic thread instead of an apparent playback failure.
- Regression coverage fixes the reported seed, meter, length and personalization. A 3,000-score Driving sweep across 200 seeds, five automatic lengths and all three meters found no gap above 0.891 seconds (3/4 maximum 0.663 seconds). The related 43 tests pass. A real Kontakt Noire rerender of the formerly failing score passed validation at 102.8 seconds and peak 0.476; whole-second RMS stayed nonzero throughout the old 20–29 second dropout. The generated artifacts remain ignored under `renders/gap-regression/`.

## 2026-09-08 — Follow the macOS default audio output

- Open live playback explicitly on the current Core Audio default rather than relying on the device PortAudio previously cached. While playing, check the default about every 0.75 seconds and reopen only the output stream when it changes; keep the Kontakt instance, MIDI sequence, and instrument state intact.
- This follows the user's macOS output choice for AirPods, wired headphones, and external interfaces. Merely connecting a device does not override an explicit macOS selection.
- Regression coverage starts on built-in output, changes the reported default to AirPods during playback, and verifies the new stream opens without reloading the instrument.

## 2026-09-08 — Replace the recurring apex flourish with a clear crest

- The messy "solo" heard around two-thirds through most pieces was the mandatory one-bar apex, not uncontrolled randomness in the longer development. The apex compressed the complete two-bar theme into one bar, enabled the style's densest accompaniment pattern, and then added an appoggiatura/resolution. Across 100 seeds per style this produced about 20–24 attacks in one bar for flowing, driving, and unfolding pieces, or roughly 2.7 times the attack density of the preceding development.
- Preserve the structural apex but state only the recognizable three-note theme head there. Limit accompaniment to harmonic anchors; register, velocity, and the existing appoggiatura carry the crest. The faster profiles now average 1.11–1.15 times their development density at the apex, with at most 10 total apex attacks across the tested styles and seeds.
- A regression covers 20 seeds in each non-Reverie style and caps both melodic and support layers independently. All 96 tests pass. A real Kontakt Noire render of driving seed 110 passed complete audio validation: 106.35 seconds, peak 0.396, RMS 0.0475, finite, non-silent, unclipped, and full note-section coverage. This verifies the rendered signal and structure, not subjective musical acceptance; the revised crest still needs listening feedback.

## 2026-09-08 — Selectable VST3 instruments

- The native app now discovers `.vst3` bundles recursively in the standard system and user Audio Plug-Ins folders and presents them by name, with a file browser for nonstandard locations. Kontakt 8 / Noire remains the default and retains its historical saved state.
- Switching safely stops the persistent engine, launches the newly selected plug-in, and opens its editor. Every non-default plug-in receives a stable path-keyed private state file; its initial default state is captured atomically, then later editor changes retain the existing previous-state recovery behavior. The selected path persists in app preferences.
- The selector intentionally shows all VST3 bundles because macOS bundle metadata does not reliably distinguish instruments without loading them. Pedalboard performs the authoritative runtime check and reports effects as “not an instrument plugin.” One instrument is hosted at a time; no fallback engine or copied plug-in/library content was added.
- Local inventory confirmed AGML, Serum, Serum2, LABS, Kontakt, Diva, Vital and other VST3 bundles are discoverable. A real four-second MIDI probe produced finite, non-silent stereo audio from AGML (peak 0.333, RMS 0.0266) and the automatically resolved Serum 2 component (peak 0.283, RMS 0.0703). LABS loaded as an instrument but its unconfigured default produced silence, so it requires choosing an installed sound in its editor before compatibility can be audio-validated. 95 unit tests and Swift typechecking pass.

## 2026-09-07 — Sparse musical-interest devices

Add inner-voice replies only in proven melody gaps, one prepared suspension at
a V–i release, and an optional final upper neighbor. Keep each as a separate
non-motif role so canonical pitch/onset recalls remain exact. Seed all choices,
cap them per piece, and expose their locations in bar metadata rather than via
new user controls. Choose the suspension octave against lead notes sounding on
both sides of the cadence; omit the complete gesture when no register keeps the
right hand within 16 semitones. See `docs/MUSICAL_INTEREST.md` for constraints
and evidence.

## 2026-09-07 — First checkpoint: real plugin audio
- Start in the empty piano-player repository; prior Ludovico stays untouched.
- First establish a real Kontakt Noire render and repeatable saved state. No substitute piano engine.
- Trial host: Spotify Pedalboard, supporting installed VST3 instruments, MIDI, plugin editor and state persistence. Avoid building a host or DAW integration unless this fails.
- Installed: Kontakt 7/8 VST3; /Users/Shared/Noire Library/Instruments/NOIRE Felt.nki and NOIRE Pure.nki.
- Use uv for Python dependency management. Local notes are the issue tracker; one domain context. User authorized autonomous routine setup, so skip setup-skill interview.
- Validation must join score/performance evidence with actual rendered audio; numeric checks cannot establish artistic quality.

## Prior attempt audit
- Current toneTransportAdapter keeps instrument null; initialization only creates metronome. Note scheduling optional-chains the null instrument, yielding silence.
- Default MIDI playback can select silent audio while no MIDI device is selected, also yielding silence.
- No Kontakt/Noire host or offline audio renderer; MIDI-only exports could pass tests without sound.
- Default form cycles four chords; existing jitter/velocity and fixed bar pedal patterns do not demonstrate convincing performance.
- Audit baseline reported 41 passing test files and 6 failing files (27 tests), including undefined Zustand persistence storage.setItem.
- Decision: clean implementation. Do not import old UI/transport architecture. Preserve the old project untouched.

## Host probe
- Kontakt 7 and 8 both load successfully via Pedalboard. Cold initialization takes tens of seconds; do not mistake it for a hang.
- uv-managed Python exposes a plugin editor but has no registered macOS application surface for UI automation. Trying installed Homebrew framework Python for the one-time setup editor; render runtime remains uv-managed.

## First real Noire audio — passed
- User loaded NOIRE Felt in Kontakt editor and closed it. Saved local state: 796,167 bytes (excluded from Git).
- Fresh uv process restored state and rendered renders/probe.wav: 20.0 seconds, peak 0.0364969, RMS 0.00443055, no clipping/silence. Render took 0.434s after plugin load.
- Kontakt logs a PresetSlotManager missing-slot warning while restoring, but the real instrument produces audio. Track as nonfatal unless output changes.
- Composition review caught wrong diatonic triad indices, incorrect dominant degree, cross-harmony pedal holds, and generation-order overlap shifting melody. These are being corrected with specific regression checks before full render checkpoint.

## Full audio baseline and listener feedback
- Ten consecutive 48-bar renders (seeds 100–109) passed, lengths 164–189s, distinct audio, peaks 0.060–0.072 before gain, no crashes.
- Seed 41: 94.87s, 267 notes, 25 pitches, velocity 42–76, energy/lead-velocity correlation .992, timing SD 11.35ms/max24ms, 49 pedal events.
- Audio input tool explicitly cannot provide listening perception to this model. Structural assessments are score-based; do not claim to have heard output.
- User listened to first sample: sounds very human, but not emotionally engaging. Wants story/whole-song rough draft before detail, constant tension and release. This establishes performance viability but composition is NOT accepted/done.
- Next approach: explicit whole-song/phrase plan drives harmonic pacing, motif evolution, register, rests and dynamics together. One earned apex and a changed return, rather than fixed section loudness.
- Fixed +12dB output gain planned (4x), not per-piece normalization; maintains dynamics while improving conservative initial level. Reverify actual audio after change.

## Continuous playback review
- Playback now keeps only current/next temporary artifacts by default; explicit --keep opts into disk retention.
- Background render errors drain the current tail before surfacing. Slow renders finish the current piece before waiting (a reported gap remains possible under extreme stalls; not claimed gapless under arbitrary host failure).
- Host initialization timeout raised to 120s. Each render writes a partial WAV and publishes its final path only after completion.
- Saved state has a local user-confirmed Noire manifest tied to SHA256; render provenance includes it only while hash matches.
- Real transition check on baseline renders 100→101: 32s excerpt, peak .0436 before output gain, boundary delta .00020, no silence around handoff. This is waveform verification, not aesthetic approval of that key change.

## Story-first revision — first full render passed
- Seed41 story plan: unfinished question; partial answer; outward expansion; retreat at ~52s; development from ~63s; one-bar dominant apex ~117.5s; released return ~141s; tonic coda ~152s. Score duration166.27s plus8s tail.
- Real Noire render:174.27s, peak .466 at fixed gain4. Revised strong audio checks pass. Shared to user for emotional-arc feedback.
- 16 regression tests pass, covering chord spelling, same-key collisions, bounded timing, minimum complete form, story trajectory, transition overload, and missing/truncated/nonfinite audio.
- Correction to prior timeout decision: Pedalboard initialization_timeout is a SOUND-detection warm-up on the empty rack, not simply a constructor deadline. Source inspection proved that raising it delays empty Kontakt. Now zero for the configured host; actual restored-state audio is checked. Startup still ~30s (plugin scan/initialization), versus ~60s baseline. The 120s experiment was stopped before rendering; no user state changed.

## Live pipeline regressions found and fixed
- First two-piece live attempt failed at second plugin reset: Kontakt/Pedalboard requires reload on main thread. Previous architecture sent render work to a worker. Current architecture keeps ALL plugin work on main thread; one background writer consumes already-rendered audio through one persistent OutputStream and a bounded queue.
- Regression tests assert plugin calls stay on main thread and render failure completes the current tail. 18 tests passed before next musical short-form fix.
- Live retry reached second real render; validation correctly rejected its 16-bar compressed form for only3 harmonic roots. Endpoint sampling erased the internal progression in a two-bar expansion. Preserve iv→V expansion and i→VI release explicitly for compressed phrases. Default48-bar pieces unchanged.
- Final48-bar seeds41–50 passed all strengthened checks with distinct underlying score signatures and audio hashes, 159–182s, peaks .268–.466, 27–31 unique pitches, velocity SD10.2–11.1.

## Live handoff verified
- ./play --pieces2 --bars16 --seed210 --keep --output renders/session-check completed normally (exit0) with the main-thread renderer and persistent background audio writer. Both real Noire renders passed; no device underrun was reported.
- Transition excerpt:32s, peak .173787, boundary sample delta .0000861, no blank handoff. Files and reports under renders/session-check.
- User accepted the revised composition as definitely nice, while asking for somewhat more pace and naming Una Mattina plus a broader screenshot reference list. Recorded in docs/REFERENCES.md. Final calibration adds seeded lyrical/flowing/cinematic character, favors flowing motion, retains the accepted story, and will be re-rendered across10 seeds.

## Final calibrated checkpoint
- Final source:20 tests pass. Ten real Noire renders seeds41–50 passed all checks with distinct score/audio hashes, including faster flowing/lyrical/cinematic variants. Evidence summary committed in docs/VERIFICATION.json; full audio/reports in renders/final/.
- Final durations131.6–165.2s, peaks .286–.448, no clipping/full-file silence/missing passages. Noire state remains user-configured and local.
- Seed41 flowing79BPM:144.7s; seed46 lyrical68BPM:165.2s; seed49 cinematic86BPM:134.2s. These provide contrasting original previews.
- Default command ./play; continuous ./play --forever; deterministic render ./play render --seed41. Use normal shell spaces before option values.
- Listening conclusion: user confirmed initial performance sounds human and story-first revision sounds nice. Final pacing follows their request and reference list. Agent cannot directly hear audio in this session; emotional judgments rely on user feedback plus explicit score analysis, not invented listening.
- Remaining limits: native plugin startup about30s; a native plugin hang can delay generation; arbitrary VST3/AU compatibility is not guaranteed; no VST2 support. A truly stalled renderer can exhaust queued audio. No synthesized fallback. Background writer bounded, temp playback artifacts cleaned on exit; --keep opts into retention.

## New active objective — reference audit and genuine stylistic range
- User wants genuinely faster/driving and much slower pieces, based on the full screenshot track list. UI explicitly postponed until the musical generator is good across these styles.
- Initial audit: existing3 character labels span only68–94 nominalBPM; same narrative,4 fixed motif contours and3 rhythm arrays. This does NOT establish broad stylistic coverage. Need reference evidence and style-specific pacing/texture/form tests plus real Noire auditions.
- User suggests a bank of musical ideas/motifs: arpeggios, left/right hand roles, question/answer, chord patterns, varied through harmony and pace. Treat as a helpful approach, not instruction to overengineer or abandon whole-piece planning. Use role-aware musical grammar and development rather than arbitrary concatenation.
- Previous goal completion covered basic rebuilt player. Current broader reference-informed style audit remains active; earlier green tests are not proof of new scope.

## Reference evidence and idea-bank implementation checkpoint
- Resolved all 14 named references to catalog recordings and measured public ~30-second excerpts with one onset/pulse extractor. Kept half/double pulse alternatives; ensemble attacks are not piano note counts. Breathtaker and No6 Sol retain explicit version-equivalence gaps. No reference audio is committed or redistributed.
- Official Butterflies score gives direct evidence of a delicate 50 BPM rubato opening and later tempo/subdivision development. This supports a slow-to-moving grammar, not copying its notes. Other references have less complete public score evidence; detailed form claims remain provisional.
- Baseline busiest 30-second passages measured only ~1.9–2.3 detected attacks/s. New profiles must change audible articulation and texture, not merely relabel BPM. Introduced spacious, lyrical, flowing, driving and unfolding profiles, plus a constrained original theme generator and role-based accompaniment patterns.
- New acceptance work: real Kontakt/Noire renders across ten seeds per profile; fixed-gain audio features; opening/build/return samples; explicit score evidence. User is away, so progress autonomously with these checks and leave human emotional acceptance pending. UI remains deferred.

## Five-profile real-audio checkpoint
- Integrated the original idea grammar into whole-phrase realization. One theme is developed through statement, answer, sequence, fragment, augmentation, compressed apex and changed return; coda retains only its head before final tonic. Accompaniment patterns and phrase lengths vary by profile. Dense repeated harmonies repedal at bounded intervals.
- First accompaniment draft remained too quiet relative to baseline. Raised support to 39 + tension*22 (+ profile/accent), keeping the lead stronger; actual rendered attack measurements now show the intended motion.
- 25 tests pass. Fifty 48-bar Noire generations, seeds310–319 per profile, passed all existing checks with 50 distinct score and audio hashes. Durations94.4–254.4s; highest peak .578, no clipping. Details: docs/audit/style-verification.json and RANGE_CHECKPOINT.md.
- Rendered busy30s attack rates for seed310: spacious1.0, lyrical2.57, flowing3.4, driving4.43, unfolding3.23. Baseline was1.9–2.3. Unfolding opening is~1.1, so pace evolves within the piece as intended. These measurements do not establish emotional quality.
- Created15 short original excerpts and3 real rendered style-boundary transitions. Joins have no nonfinite/clipped output; maximum boundary sample delta~.00121. Full pieces/excerpts remain local and ignored.
- Human listening remains pending because user is away and this agent cannot directly hear audio. Score-based concerns: spacious may overdo silence; driving has a strongly active opening and relatively compact default duration. No UI; broader goal is not declared complete.

## Continuation: physical key-release audit
- Previous goal turn classified as progress: it changed composition and produced reference/range evidence. Current continuation inspected the clean committed state before selecting more work.
- Found left-hand bass keys held while accompaniment moved more than a tenth away (e.g. 98 such bass/accompaniment overlaps in the driving seed310 score). Sustain should carry this resonance after the fingers release.
- Constrained simultaneous bass/support voicing to a generous tenth, released earlier left-hand keys before wider travel, and removed the old extra bass-answer filler that crowded the new patterns. Kept performed attack timing and pedal control. Added regression across ten seeds per profile; 26 tests pass.
- Re-rendered all50 pieces through actual Noire. All audio/performance checks and distinct-score/audio checks pass again; maximum peak .578. Refreshed15 excerpts and3 transitions. New busy30s measurements: spacious1.0, lyrical2.5, flowing3.33, driving4.3, unfolding3.4.
- Completion audit in docs/audit/GOAL_STATUS.md preserves the full objective. Artistic/reference-vibe acceptance remains unverified without listening; no completion claim and no UI. Avoid speculative edits simply to keep an unattended loop busy.

## Listener acceptance and next musical priority
- User heard the latest samples: “sounding pretty great.” This supplies the previously missing positive listening evidence for overall sound. Specific criticism: driving-build should feel resolved earlier; delayed resolution can feel odd.
- Inspected actual seed310 driving score: development starts31.1s, last sustained V7 region starts51.1s, apex ends60.2s, tonic arrives60.2s. The30s build excerpt ends61.1s, giving only~0.9s of the tonic arrival. Both prolonged harmonic deferral and excerpt framing are relevant; do not dismiss listener feedback as merely a crop issue.
- Next compositional priority: intermediate phrase arrivals within long development, then renewed tension; vary cadence strength and preserve the main climax. A texture/dynamic dip alone is not harmonic resolution. Evaluate complete buildup-plus-arrival excerpts.
- ML assessment: worth a future comparison using a pretrained symbolic model as a phrase proposer, rendered through the same Noire/performance pipeline. Training from scratch on a small reference MIDI collection is not the next justified investment. Compare against the current accepted generator before adopting added complexity; avoid assuming next-note prediction guarantees narrative/cadence control.
- Practical remaining work: cadence refinement, longer-session variety and transitions, then a minimal player interface once those are accepted. Full-song reference analysis/version gaps remain documented, but absence of agent audio perception no longer negates the user's positive listening judgment.

## Authorized priorities and cadence/session milestone
- User authorized cadence refinement, session variety/transitions, then a minimal performant macOS player. Updated scope in docs/PRIORITIES.md; goal API cannot edit/resume an existing blocked objective, so do not falsely mark it complete to replace it.
- Development now includes brief V–i sentence arrivals with a melody landing and lowered local tension; the final dominant occupies two development bars plus the apex rather than stretching across many bars. Seed310 driving audition now includes local arrivals at5.49/12.79/20.05s and main arrival29.08s within a40.01s complete development/release clip.
- Re-rendered50 pieces through Noire after this change. All existing score/audio gates pass; cadence regressions cover32/48/80bar forms. Existing favorable listener feedback remains the baseline; the new cadence clip is ready for further feedback.
- Added deterministic session planner: avoids adjacent automatic character repeats, varies fifth/mediant key moves, uses character-appropriate lengths (spacious32–48; lyrical40–56; flowing48–72; driving64–96; unfolding48–64). Explicit style and bar overrides remain fixed. Both CLI and desktop use it.
- Rendered20 planned pieces,52.6minutes of original Noire music, and19 real audio joins. All render gates passed; joins finite/unclipped, score hashes distinct. Evidence docs/audit/session-verification.json. This is offline audio verification, not a claim of listening to an hour.

## Native macOS player delivered and exercised
- SwiftUI window with Play/Stop (Space), character picker and live volume; 292KB local app bundle, no browser runtime or external Swift packages. UI owns a direct persistent Python subprocess through a small line-JSON protocol. Renderer stays on its main thread; one bounded audio writer keeps controls responsive and the instrument warm.
- Review caught startup Play→Stop cancellation being erased, first-piece metadata persisting across later pieces, and ignored device underruns. Fixed using generation tokens, per-buffer playing events and explicit underrun errors. Full suite now36 tests passes.
- First development launch stalled before plugin initialization. A process sample showed Python blocked opening path configuration; macOS TCC logs confirmed a Documents-folder prompt. It later reached real playback. Packaged engine/config into ~/Library/Application Support/Piano Player/engine and installed app into ~/Applications/Piano Player.app, removing runtime dependency on Documents. Local Noire state is private mode0600; libraries/plugins remain installed originals.
- Avoided uv exact-sync removing audit libraries under a live analysis process: launcher now uses --inexact, confirmed in official uv docs. Retried audio feature analysis successfully.
- Computer Use verified installed native layout, character selection (Driving), low-volume playback, Stop returning to Ready, warm restart reaching Playing in roughly3–4s, and Quit while playing. Process inspection confirmed both app and engine PIDs gone after Quit; no orphan playback. Playing events follow successful real output writes; no device error shown.
- Observed idle CPU0% for UI and warm engine; UI RSS~86MiB and warm engine~1.07GiB including Kontakt/Noire/buffers. Cold plugin initialization remains~30s; native UI remains interactive. Closing app requests graceful cleanup, then force-terminates a stuck child after2s. Ad-hoc bundle signature verified; this is a local install, not a notarized distributable.
- Musical checkpoints:50 cadence-revised Noire renders plus20 session-plan renders (52.6minutes),19 audio joins,36 tests. Complete driving development-and-arrival audition saved locally. Remaining artistic refinements can follow listening feedback; the user's authorized minimal player is now functional and tested.

## Impact refinement and independent review checkpoint
- Defined impact as memorable identity, meaningful development, contrast, earned arrival and phrase direction (docs/IMPACT.md). Kept existing cadence bounds and native player architecture.
- Preserved five seed310 baseline Noire renders locally before edits. Added style-specific register trajectories and accompaniment thinning, cycled development transformations, reserved a higher compressed crest, shaped within-phrase velocities and kept the return's original head while changing its answer.
- First iteration revealed chord fitting could replace an already-harmonic theme head. Corrected this rather than accepting metrics alone; actual opening/return interval now agrees across all50 profile/seed cases.42 tests pass.
- Final50 actual Noire renders (ten per profile) pass all audio/performance gates with distinct scores/audio. Duration94.4–254.4s; max peak .554. Refreshed15 excerpts plus complete driving development/arrival sample. Metrics and score inspection establish implemented structure, not perceived emotion; no agent claims to hear these files.
- Independent review requested against explicit criteria. Macro form/harmonic plot remains shared; stylistic contrast comes from pacing, register and texture. Pre-apex thinning is not silence. These are documented limits, not claims of universal emotional success.
- During installed-app inspection discovered an actual PortAudio output error after the default output changed to Zen Zone. Investigating explicit-retry recovery before final deploy; do not treat offline renders as proof of live audio routing.

- Independent reviewer issued a qualified engineering pass in docs/audit/IMPACT_REVIEW.md: no musical-code blocker; no claim of hearing audio or guaranteed listener impact. Full-file baseline/revision waveform features saved separately in impact-audio-features.json.
- Live output recovery uses the documented sounddevice query_devices(kind="output") API and retries exactly the selected system default once; it does not reset PortAudio through private APIs or switch outputs. Fresh-process opening of Zen Zone succeeded. Recovery regression reproduces constructor error -9986 and confirms renderer retention. See https://python-sounddevice.readthedocs.io/en/latest/api/checking-hardware.html for public device queries.

- Updated installed app reached Playing on Zen Zone with real Noire writes, then Stop returned to Ready through Computer Use. Closed app/engine before final deployment. Added failed-start cleanup before retry;44 tests pass. Final deployed source equality verified. Device-change regression is simulated; current hardware playback is separately verified, not proof every Bluetooth transition is handled.

## Snappier native playback, arrangements and iteration loop
- Measured before editing: imports0.096s, Kontakt ready27.854s, first verified64-bar piece29.820s. A split probe later measured16.178s plugin loading plus14.213s state restore. Cold initialization remains third-party work; no invented speedup claim.
- Native app now sends prepare on launch and character change; engine keeps one fresh verified piece. Matching Play consumes it; queued Play during preparation shares work. Stop triggers one new preparation. Explicit policy matching prevents an auto-prepared planner from leaking into a named-character session. No disk song bank or background login service.
- Real desktop protocol probe: prepared Play reaches first successful device write in0.454s; preparation32.33s; Stop-to-idle1.682s. Audio stops before the lookahead render completes. Native Computer Use confirmed warming UI, fast Playing, Stop, new preparation, character change and correct subsequent playback.
- Added three weighted seeded arrangement routes with proportion changes; isolated RNG avoids a fixed seven-song cycle or disturbing unrelated musical randomness. Shared development/singleapex/release/return/coda preserve listener expectations.50 real Noire renders pass (ten per style);15 excerpts refreshed. Independent allocation review covers500 seeds × five styles × seven lengths, no structural blocker.
- Added bounded rotating local diagnostic JSON for initialization stages, every render, firstaudio and errors with seed/style/bars/tonic. Logs failing to open do not prevent playback. Failed renders and audio-open errors clean their known artifacts.50 tests pass.
- Added repeatable instrument benchmark and real desktop protocol probe, plus docs/DEVELOPING.md. Native Help menu opens diagnostics. Reviewed stale UI intent and failed-stop writes, preserving error state instead of overwriting it with loading. No extra runtime framework; SwiftUI and one persistent engine remain the architecture.

## Per-piece identity diagnosis — September 7

Inspected current composition/ideas/impact code and actual post-realization motif pitches, onsets, and phrase harmonies for seeds 310 driving, 311 flowing, and 312 lyrical (48 bars). No implementation change or new audio render in this diagnostic checkpoint; this is score inspection, not a listening claim.

Diagnosis: partial agreement. Persistent original themes and formal repetition already exist. Seed 312 repeats its entire seven-note opening three times; seed 310 repeats its ten-note opening twice. The tonal center is fixed throughout each piece, with functional minor harmony and repeated V–i arrivals; session key transitions are between pieces. Unconstrained modulation is not supported by evidence.

More specific causes: independent register targeting and chord snapping can change the realized head even when metadata says statement. Seed 312 opens 75,77,78; developmental statements start 78,77,78 then 82,77,78. Seed 311's nominal repeated opening changes an internal pitch 70→67, then halves the final phrase's rhythm when the section has one leftover bar. Section allocation compresses entire themes into leftover bars, creating unplanned acceleration beyond the explicit apex. Release augmentation drops alternate notes instead of simply lengthening an intact phrase. Development transforms every phrase according to the same four-operation cycle across seeds, weakening individual piece identity despite common source material. Strong existing repetition means adding indiscriminate repeats risks monotony.

Tell the user this diagnosis before proposing a fix, as requested. Goal remains active: a tunable coherence/exploration implementation and real Noire verification have not yet been performed. Next work should target audible preservation of complete phrase identity, not add a redundant theme bank or constrain nonexistent intra-piece modulation.

## Coherence implementation and review — September 7

Following the diagnosis delivered before proposing changes, implemented one 0–1 Coherence parameter (default 0.7) through composition, CLI, desktop preparation/play protocol and persisted native slider. It selects recognizable phrase recalls while preserving each seed's theme, tonic and style. Preparation identity now includes both character and coherence. Slider changes prepare after a 300 ms debounce; controls remain disabled during playback. No new runtime dependency or piano engine.

The composer caches the opening's realized pitches and recalls its complete score rhythm rather than reinterpreting degrees under independent chord snapping/register decisions. Musical dynamics, accompaniment and rubato continue to follow the form. Short final phrases retain source timing and truncate to a fragment; only the explicit apex compresses the full theme. The source span fits an available release phrase in short forms. Scalar thresholds select discrete phrase decisions, so neighboring settings may legitimately coincide for one seed.

Independent sol review identified overly late recalls for four-bar themes and harmony copying that could overwrite cadence targets. Revised to allow four-bar developmental recalls, retain V–i cadence slots and the changed return's final tonic, and avoid adding a separate tonic melody note inside an intact recall (the tonic bass still lands). High coherence also permits additional release recalls. Lower settings retain the prior transformations; this is not a replacement random-note mode. The shortest 16-bar forms use a complete release recall when development cannot accommodate it before the final dominant.

Verification distinguishes matching final MIDI pitch/onset patterns from acoustic equality. Tempo and performance differences are intentional. Float rounding at half-thousandth beats initially caused false mismatches; comparisons now use the score's actual ten-thousandth-beat precision as integer ticks. Tests cover exact pitch/score-rhythm recurrence, deterministic/monotonic control effects, cadences and seven lengths from 16 to 96 bars. Revised real-render gate and native UI verification are in progress; do not treat intermediate audit output as a completed gate.

Native verification caught an accessibility adjustment edge case: SwiftUI slider editing callbacks did not run for AX Increment/Decrement. Replaced callback-only preparation with a 300 ms cancellable main-queue debounce in the value setter, covering mouse/keyboard/accessibility changes without a render per drag step. Swift typecheck passes; native recheck follows.

Coherence completion: 56 tests passed; revised 170-render Noire gate completed with every check passing and distinct seeds in each setting/style group. All 170 rendered scores exactly equal a fresh composition from current source. Independent follow-up found no material blocker. Native rebuild/install and Computer Use confirmed persisted settings, AX-triggered fresh preparation, actual first-audio seed matching, continued settings across subsequent pieces, clean Stop and restored 0.7 preparation. Source/installed Python comparison passed. See docs/audit/COHERENCE_REVIEW.md for evidence and honest structural read of three samples; docs/COHERENCE.md for ear-adjustable usage. No listening perception is claimed.

## Native instrument editor — September 7

User requested access to the connected plugin UI to replace instruments or layer sounds such as strings + piano in Kontakt. Added a generic Instrument… / Done control using the loaded plugin's real `show_editor(close_event)` on the engine main thread. Official Pedalboard docs and the installed VST3Plugin docstring confirm main-thread/blocking behavior and threading.Event closure. Playback stops and prepared audio is discarded before editing; close saves the plugin's raw state and the UI prepares fresh audio. Layers inside Kontakt use MIDI channel 1/Omni and the main stereo output, per NI routing documentation; no extra synthesizer or multi-plugin host was introduced.

State writes use atomic replace with a 0600 temporary file and preserve the previous changed state/manifest. Edited provenance is generic rather than falsely attributing arbitrary racks to Noire. App installer now seeds only missing private state, so rebuilds cannot reset user-selected instruments. Save errors retain the live renderer for retry. Existing quit requests close the editor through the documented event. No live tweaking during pre-rendered playback: close/apply then Play is explicit in the UI/docs.

60 tests pass including edit-after-prepare invalidation, edit-during-play writer shutdown, same engine thread ownership, editor Quit, backup state and failed/empty save preservation. Native editor and real-audio checkpoint pending.

Instrument editor verified: user confirmed the real Kontakt plugin window was visible. Computer Use exercised Instrument… → editing (Play/settings disabled) → Done → fresh preparation → actual Playing → Stop. The editor saved a new private state hash `2eea0beeff1bdb323a73d3a7f93ee7c586e185e1f7fde7aeb0fb72cbf55acc6a`, with previous-state backup present. A rebuild preserved that hash. A separate fresh Renderer reloaded this state and passed ten consecutive real-audio renders (seeds 610–619, 48 bars, automatic styles), with distinct scores/audio, all validation checks true, maximum peak 0.526. See docs/audit/instrument-editor-verification.json. All 60 tests and Swift compilation passed; installed engine equals source. Computer Use cannot target the Python-hosted window directly, so no automated patch change or layered-rack audition is claimed; real window visibility was confirmed by the user, and layering uses Kontakt's documented channel/output behavior. Reopen the editor for the user after committing.

## 2026-09-07 — Personalization controls (in progress)

Choose three independent modifiers over a larger character menu: Pace (0.8–1.2 times the complete tempo map), Texture (repeatable accompaniment thinning/filling), and Touch (velocity emphasis weighted by structural tension). Coherence remains the phrase-return control. Neutral .5/.5/.5 retains the existing score and performance; avoid introducing additional harmony/mode generators without comparable musical evidence. Keep the four controls in a collapsed native Personalize disclosure with Reset; persist preferences, debounce preparation, include all settings in prepared-audio matching and diagnostic records. Continuous pieces inherit the settings.

Texture leaves melody, bass, harmonic routing, retreat/coda and pre-apex breath protected. Higher texture fills eligible events from each character's existing accompaniment grammar, avoiding a new random-note layer. All edits precede the existing same-key and hand-span cleanup. Pace changes the score tempo map, not rendered audio playback speed. Touch changes MIDI attacks and dynamic contrast, not output volume.

Verification underway: 68 unit tests passing, 100 real Noire endpoint renders (ten seeds for each of five characters at both extremes), three same-seed listening comparisons. Native inspection also found a pre-existing no_clipping failure after the user's newer instrument-state save (c4cab98d…), so investigating gain before deployment. Runtime state remains independent of original Noire verification state.

### Completed personalization evidence

- 70 tests pass, including score invariants, dynamic-arc checks, neutral behavior, malformed settings, prepared-seed reuse/invalidation, continuous propagation, and host headroom regression.
- 50 neutral scores (five characters × ten seeds) exactly match HEAD's prior composition implementation, excluding newly added customization metadata. Independent sol review found no concrete melody/cadence/cache regression.
- 100 real original-Noire renders: ten consecutive seeds 710–719 for each character at all-low and all-high settings. All validation gates passed; each group has ten distinct score/audio hashes. Duration 80.03–316.02 seconds, maximum peak 0.7898. Evidence: docs/audit/customization-verification.json, reproducible via `uv run python -m scripts.verify_customization`.
- Three additional complete same-seed Flowing comparisons: renders/customization/{original,intimate,sparkling}/piece-710.wav. Original score 114.6s/330 notes, intimate 119.4s/276 notes, sparkling 104.2s/340 notes. These retain the same echo form and lead pitches while changing accompaniment, timing and attack. Structural interpretation: intimate exposes the tune more; sparkling gives the same arc more momentum. No claim of direct listening or proven emotional superiority: audio was rendered and measured, and these files are supplied for listening.

### Host gain diagnosis and fix

The installed app already showed no_clipping errors before deployment, after the user saved instrument state c4cab98d…. Reproduced the failed seed 473731812 with 96 Driving bars at unity host gain: peak 0.3517 and every gate passed. At the old 4× gain that becomes 1.4068. This isolates host gain as sufficient to cause the output overload; it does not establish whether an instrument itself contains intentional distortion.

Added downward-only full-piece scaling when post-host-gain peak exceeds 0.9. FLOAT storage preserves over-range samples before this step. Processing remains in four-second blocks, quiet output is unchanged, and one scale factor preserves all relative dynamics rather than compressing or limiting attacks. Provenance records pre_headroom_peak and effective_gain alongside requested gain. SoundFile r+ read/seek/write behavior verified against official documentation (https://python-soundfile.readthedocs.io/en/0.13.1/). A failing regression rendered 1.4 peak before the fix and 0.9 after, preserving 2:1 dynamic ratios.

Ten further real renders with the user's current instrument, seeds 473731812 and 810–818, passed all gates; nine consecutive tail joins passed. Peak 0.9000, effective gain 2.33–2.73. Evidence: docs/audit/customization-runtime-headroom.json. No instrument state or library changed by the fix. It cannot undo clipping produced inside a plugin.

### Native human-facing guidance

Personalize is collapsed on launch; it contains Pace, Texture, Touch and Coherence, with plain-language endpoints and visible explanations, automatic-save/next-Play guidance, and Reset to defaults. Each Character has a contextual description. Expanded layout reduces decorative header space; visually inspected at 370×782. Native accessibility exposes all names, values and help. Pace adjustment .5→.6 caused a fresh render with the exact settings in diagnostics and persisted across relaunch. Reset restores .5/.5/.5/.7. Deployment preserves user runtime instrument state.

Final native Play emitted first_audio for the already-prepared seed 285249112 and rendered successor 285249113 with neutral settings. The user then opened Instrument while testing; the editor is left open and music controls correctly show disabled. No further UI actions are needed. Installed source matches this checkpoint; current runtime instrument edits remain under user control.

## 2026-09-07 — Live instrument editor and continuous MIDI playback (in progress)

Research: Pedalboard VST3Plugin.show_editor owns the main thread/event loop; MIDI processing releases the GIL and can run on a worker. Read the official API and upstream ExternalPlugin.h showEditor/renderMIDIMessages code (https://spotify.github.io/pedalboard/reference/pedalboard.html; https://github.com/spotify/pedalboard/blob/master/pedalboard/ExternalPlugin.h). A real Kontakt probe produced 40.26 seconds of non-silent audio in 0.59 seconds while its editor was open, with exactly 2048 frames per call. The small duration epsilon is .01 **frame**, not .01 seconds, to guard float-duration truncation.

Replace desktop render-ahead WAV playback with a single audio worker sending 2048-frame MIDI/audio blocks to the same loaded plugin whose editor runs on the main thread. No second instrument instance, no editor-close reset/reload, no pre-rendered stale patch audio. Offline CLI rendering and its full-file verification remain available. Editor visibility is an independent protocol/UI field: Play/Stop and open/close work independently. Save state between processing blocks after editor close/quit. The score cache survives instrument edits because it stores composition rather than audio.

Continuous playback prepares the next score on one bounded composition executor; the plugin retains voices across the 1.25-second inter-piece decay interval. Output gain can only decrease to retain headroom within a session, avoiding upward normalization/pumping when a new rack is louder. This live protection is necessarily different from offline whole-piece gain adjustment; quiet default Noire keeps its gain. MIDI controls release pedal/keys then fade on Stop; never reset/reload a plugin with an open editor. The UI explains that instrument edits are heard while playing. Composition timings, first-audio, six-second health and end-of-piece processing maxima are logged for the iteration loop.

Independent review caught cold-editor transport state leakage and the tail=0 end-event invariant; fixed both. Moved next-piece composition ahead of the boundary. Priming failure remains recoverable with editor open. Live audio verification and native interaction are ongoing; musical devices are being refined for physical right-hand span before final renders.

### Live checkpoint completed

Final composer verified through 50 offline Noire renders and ten more complete Noire captures using live 2048-frame blocks while the actual Kontakt editor was open throughout. All gates passed; ten captured JSON scores exactly match the final composer. Files: docs/audit/musical-interest-verification.json and docs/audit/live-editor-verification.json. The latter records per-block median, p99 and maximum compute time against the 46.44ms audio deadline. Musical review also corrected secondary-voice RH span across 510 scores; suspensions are now complete, physically feasible gestures or absent, never partial unresolved additions.

Actual-device testing caught the channel-major→interleaved layout mismatch (`data must be C-contiguous`) that WAV writing tolerated. Renderer.live_block now makes one small contiguous stereo buffer, with a regression test. Device output also exposed six-second queue draining on Stop. Use the documented stream abort after release/fade to discard pending device buffers before context cleanup (https://python-sounddevice.readthedocs.io/en/0.3.15/api/streams.html). Measured real-device prepared Play 0.405s and Stop-to-idle 0.217s, cold preparation 29.49s; docs/audit/live-desktop-latency.json. These are device writes, not a claim about wireless speaker acoustic latency.

70 tests pass, including editor-before-Play, editor-during-Play, Stop/restart while editor remains open, close-editor without stopping, quit/save/pedal release, score cache identity, continuous settings, malformed commands, cold-start cancellation, output reconnect, retry after underrun while editor remains open, MIDI event boundaries, headroom and interleaved audio buffers. Removed obsolete WAV-cache tests when replacing that desktop path; CLI offline functionality remains unchanged.

Native verified: Play requested during warmup while Instrument opens; Playing and Close instrument displayed together; first live piece 438748025 completed 3,088 blocks with max processing 10.41ms; next piece 438748026 began immediately at the next block and its editor-open health maximum was 12.24ms. No underrun. Closing Kontakt saved state without interrupting Playing. User's current personalization (pace .6543533, texture/touch .5, coherence .7) preserved. Final bounded-stop update deployed after the native checkpoint.

## 2026-09-07 — Meter and phrase regularity
User reported occasional awkward meter. Reproduced two concrete causes with failing tests: theme gaps were arbitrarily rescaled (e.g. 0.924 beats rather than a notated subdivision), and weighted section allocation yielded odd spans such as seven bars. Bars themselves already contained exactly four quarter-note beats. The broken accompaniment also used uneven offsets unrelated to its duple pulse.

Kept fixed 4/4 rather than adding a control for an implementation issue. Theme attacks now use quarter-beat subdivisions before musical augmentation/diminution; tolling and broken patterns use regular duple positions. For even lengths >=18, allocate complete two-bar units; development plus its one-bar apex completes four-bar sentences. Other sections can contain conventional two-bar extensions. Explicit short/odd CLI lengths retain compressed forms, but still have four beats in every bar. The last two coda bars now move V7–i; final melodic tonic lands on beat three with two beats to settle. Triplets, syncopation, short ornaments, varied articulation and shared rubato remain intentional, not meter errors.

Added score meter metadata and validation of four-beat bar boundaries against the tempo clock, note/bar assignment and structural melody subdivisions. MIDI export previously used a fixed 120 BPM seconds-to-ticks encoding: audible timing worked but DAW barlines were misleading. Export now uses the real tempo map and a 4/4 signature, verified against performed event seconds within 2ms.

Verification: 74 tests; 10,000 themes; 2,500 scores across five characters and five lengths; ten distinct back-to-back real Kontakt Noire renders (seeds 1010–1019) passed all audio/performance/meter gates. Durations 93.8–254.4 seconds, peak <=0.537. Repro: `uv run python -m scripts.verify_meter`; evidence docs/audit/meter-verification.json, ignored listening files renders/meter/. All five characters have two full samples. Structural assessment: steadier rhythmic footing and a more explicit closing payoff; sparse characters still contain deliberate listening space. These checks do not establish a subjective listening improvement; no claim of directly hearing the renders. Installed updated engine via ./player --build-only, preserving runtime instrument state and user controls.

### Meter completion audit: all voices, not just lead melody
The next audit found that the initial checker ignored secondary voices and did not validate the meter label or note grid-time mapping. Fixed those omissions; sparse replies now use quarter-beat positions and a half-beat answering gap, suspension preparation is on 3.25 with resolution at 0.5, and the apex ornament anticipates beat four at 2.75. Small expressive offsets remain in seconds, separately bounded. Explicit intentional subdivision policy: binary subdivisions for all duple roles; thirds only for accompaniment-triplets. Note releases/pedal are articulation, not onset-meter deviations.

Added native 4/4 display and plain-language help. No new meter selector: the requested goal is consistent, identifiable meter, and current generation is intentionally 4/4. Other signatures are not falsely advertised. Tests deliberately corrupt the meter label, accompaniment beat and performance clock and confirm rejection.

Completion evidence on final score code: 76 tests pass; 1,800 scores across every automatic length, five characters, 100 seeds per character and pace/texture/touch extrema pass all seven meter checks plus section-unit and closing-cadence checks. Ten fresh back-to-back Noire renders pass the expanded checks and existing audio/dynamics/pedal/harmony gates, with ten distinct audio hashes and peak <=0.537. Reproducible with scripts/verify_meter.py; reports in docs/audit/meter-score-audit.json and meter-verification.json. These tests prove the declared rhythmic contract, not a subjective preference or audio-only meter transcription.

## 2026-09-07 — Theme identity before arrangement
User requested four independently verified outcomes: recognizable rhythmic hook, connected answer with arrival, development changing one dimension at a time, and a familiar post-apex return. An independent agent audited emitted notes and found that the prior head contour repeated but its IOIs did not, the answer often did not reach tonic, and development simultaneously changed contour, harmony, register, density and pace.

Composition now begins with an original three-note unequal-IOI hook. Its rhythm and contour repeat within the phrase. A short seeded ending approaches tonic on a strong half-bar beat, while the question version keeps its ending open. The answer preserves the actual sounding opening hook and gets an explicit sustained tonic arrival. The first changed-return phrase is structurally guaranteed at every Coherence value; optional extra callbacks remain variable. Coherence never removes the piece's essential homecoming.

Development is organized in complete four-bar sentences. Between successive sentences only one structural axis changes: accompaniment pattern density, melodic octave, supporting harmony cycle, then nominal pulse. The theme itself remains recognizable. The last three development bars form an explicitly separate cadential approach to the single apex. Normal player lengths reserve at least two complete sentences. Compressed 16/24-bar CLI forms have less room and may omit between-sentence development; the 16-bar minimum now reserves a full two-bar homecoming and uses a VI retreat to retain harmonic motion.

Independent negative feedback drove a real fix: moving the melody up an octave sometimes restored a previously colliding accompaniment attack (132 failures in the initial 1,800-score audit). Reserve both melodic octaves when voicing development accompaniment so the actual emitted pattern, not merely the planned mask, stays fixed during register changes. Suspensions now avoid actual overlapping melody intervals rather than rejecting pitches merely used elsewhere in an entire bar; this preserves the optional device with the new theme without violating hand-span or same-key rules.

Three before/after real Noire examples were rendered at seeds1020 flowing,1021 lyrical,1022 driving. The user independently heard the matched Driving example and said: “piece 1022 revised immediately sounds way better.” That is positive listening evidence for the melodic direction, not an assertion that the user judged every piece or the full return.

A fifty-render run passed audio and identity gates but found two Spacious seeds with identical pitch/rhythm scores despite different performance timing. Expanded only the ending grammar (later neighbor or optional stepwise connector); preserve the hook's rhythm and contour. The final ten-seed batch now has distinct structural scores in every character. Rerender and independent final-review evidence are being collected under docs/audit/theme-render-verification.json and THEME_INDEPENDENT_REVIEW.md. New regressions use the separately authored audit and deliberately corrupt actual hooks, arrivals, returns and accompaniment notes.

### Theme identity final verification
Final independent reviewer PASS: 5,400 scores across five styles, six lengths, three Coherence settings and three Texture settings, with 7,983 applicable complete-sentence transitions. All four objectives pass at emitted-note level. The familiar return is both quieter and lower than the apex, including at Coherence0. Texture extremes intentionally mask 2,688 accompaniment-only changes without introducing another changing axis. The short CLI-form exception is explicit; every automatic player length has at least two complete development sentences. An additional 540-score pass covered all actual automatic length choices with meter and independent identity checks.

Final Noire batch: 50/50 audio and independent theme checks pass; 50 distinct pitch/rhythm score hashes and 50 distinct audio hashes, peak <=0.725. Every saved final JSON was compared against current compose() output and re-audited. 80 tests pass, including corruption tests for the independent checker and the previously duplicated seed pair's batch. User's positive matched listening impression provides a separate artistic signal; the automated reviewer does not claim subjective hearing. Updated engine and concise Coherence guidance deployed through ./player --build-only, preserving instrument state and user controls. Evidence and limits: docs/audit/THEME_INDEPENDENT_REVIEW.md, docs/audit/theme-render-verification.json.

## 2026-09-07 — Selectable 3/4 and 12/8

User explicitly requested other meters. Added one native Meter selector, persisted independently of character and the existing personalization sliders. Default remains 4/4, byte-equivalent score behavior. Desktop preparation, subsequent pieces, CLI playback/render/verify and MIDI export all carry the chosen meter. Diagnostics record it. No plugin or instrument-state changes.

Use a small rhythmic-realization stage after the shared canonical story/theme composition: 3/4 contracts each bar into three quarter pulses with eighth-note accompaniment positions, lighter offbeats and third-beat closing arrivals; 12/8 uses dotted-quarter pulses with long-short melody and selected filled three-eighth accompaniment pulses in active sections. Phrase counts and harmonic destinations remain shared. This is a bounded extension rather than a new graph engine or independent composer per meter. Source theme/story coordinates remain canonical; emitted score, clock and bar metadata are authoritative.

Checkpoint corrections: explicitly land waltz closing tonics on beat three, rather than the syncopated proportional mapping; preserve articulation lengths relative to moved onsets so compound-meter short notes are not accidentally reduced to near-zero duration. Same-key collision cleanup runs after rhythmic realization. Existing microtiming stays in milliseconds and pedal follows the rebuilt bar clock. Validation now checks the declared quarter-note bar width and explicit compound subdivisions; exported 12/8 metronome marks dotted quarters.

Subjective limit: the score suggests a shorter, swaying 3/4 setting and a broader rolling 12/8 build, but these are structural interpretations, not an assertion of human listening. Real renders are provided for comparison. The user's earlier positive response to revised1022 predates these meter changes.

### Other meters completion evidence
Final code: 85 tests pass, including 300 new-meter scores across both signatures, five characters, three lengths and ten seeds; MIDI signature/performance roundtrips within 2 ms; same-key overlap checks; and meter-change preparation invalidation. Twenty final real Noire renders (ten consecutive seeds per new meter, each covering every character twice) pass all score/audio/dynamic/pedal/harmonic checks. All 20 underlying scores and audio hashes are distinct; duration 54.3–175.5 seconds, peak <=0.610. Every final saved score was compared to current compose() output. Evidence: docs/audit/other-meters.json. Kontakt's existing nonfatal PresetSlotManager diagnostic appeared; actual audio checks passed.

Final engine deployed with ./player --build-only, installed source equality checked. Expanded UI initially clipped Reset after adding the selector; reducing expanded stack spacing corrected the layout, verified by native screenshot. Persisted 3/4 survives relaunch, 12/8 selection reaches engine diagnostics and prepares the following piece in the same meter. On resuming Sep8, the user was already playing 12/8; preserved that playback. Native Playing state and first_audio/live_health confirm live execution, with max observed processing 41.4 ms below the 46.4 ms block deadline in that snapshot. This is a runtime health observation, not an acoustic latency measurement. Local 96-bar composition averages: 4/4 6.3 ms, 3/4 10.9 ms, 12/8 12.1 ms. Instrument edits were saved on restart and the private deployed state was not overwritten.

## 2026-09-08 — Austin Farwell reference study / Reverie (in progress)

New goal: original compositions with the musical character of the supplied Austin Farwell catalog. Representative evidence: official Evening Sky recording downloaded to ignored `.local/references/`; Hal Leonard authorized preview pages for New Home and By the Seaside (same directory). Reference assets are analysis-only, never inputs to the composition RNG or committed assets. YouTube topic uploads for New Home returned unavailable; artist performance upload is being tried. No licensing prompt from Kontakt so far.

Score observations: New Home opens in 3/4 at quarter=100, high sustained melody with a short turn, bass plus middle-register chords, explicit rit./fermata/a tempo, later 4/4. By the Seaside starts 4/4 at quarter=90, both-hand broken figures, sixteenth-note motion, p→mf→f→p changes, crescendo/diminuendo, rit./a tempo, and later a written 5/4 bar. These are observed from publisher previews, not inferred from track metadata. User's earlier requirement for consistent selectable meter remains; expressive time should first come from an honest shared tempo clock, not arbitrary extra beats.

Implementation direction: one new Reverie character; retain established whole-piece form and hook/answer/return logic, introduce major harmony, longer opening note in original motifs, alternating rippling/rocking accompaniment, and a shared two-bar tempo/touch envelope. Preserve old five characters. No ML training or copied reference melodies. Need actual rendered comparisons, stable batches, UI deployment, and additional review before goal completion.

Initial acoustic measurement: official Evening Sky 131.947s, 2.48 detected onsets/s, median IOI .331s, 10th–90th IOI .174–.720s, active RMS spread 14.01dB. These are algorithmic features, not a subjective listening review and not proof of tempo rubato (IOI also includes written rhythm). Initial implementation render in progress; initial suite found expected minor-only assertions plus real policy issues (missing pre-crest breath and development density growth), being fixed before further rendering.

### Reverie verification and user-directed clarity revision

Implemented native Character choice plus UI guidance, major-key harmony, original longer-note hooks, alternating broken-chord figures, shared phrase rubato/shading, true 3/4 waltz opening/return voicings and selective melody harmonization. Retained fixed selected meter rather than introducing the references' written meter changes. Initial 30-render batch passed; user heard the 48-bar 3/4 seed2102 draft and confirmed movement toward the Austin Farwell feeling, but reported muddy/busy notes. This was an actionable listening result, not inferred from metrics.

Diagnosis loop: saved exact heard score/audio in `renders/reverie-waltz/piece-2102.*`; `scripts/clarity_probe.py` renders one-variable variants for pedal, octave spacing and density. Ranked hypotheses were pedal accumulation, low-register crowding, and excess accompaniment/secondary voices. Score inspection found up to 11.96 seconds between pedal releases and up to 14 distinct support attacks/bar after 3/4 realization. Acoustic proxies on identical Noire state: 130–500Hz power share of 40–5000Hz baseline .4667; re-pedalling alone .4166; octave-spacing probe .4757; density probe .4085. These are proxies, not a mathematical proof of perceived muddiness. Raising register alone was not adopted.

Correction: refresh pedal each bar; halve the source accompaniment attack vocabulary to eighth-note motion; restrict extra melody harmony to occasional phrase landmarks at normal Texture. Kept warmth, original lead pitches, performed timing, lead velocities, rubato and story intact. Added failing regression for missing bar-by-bar pedal release / excessive attack density; it failed on the reported score behavior, then passed. Compound 12/8 correctly permits twelve eighths; 3/4 six, 4/4 eight. Final same-seed score drops 497→382 notes (23.1%); lead pitch/timing/velocity signature exactly unchanged. Final low-mid share .3805, active RMS spread11.56dB, detected1.69onsets/s. Controlled probe and final measurements in `docs/audit/reverie-clarity.json`. User has been given a20s revised development/apex excerpt; final subjective clarity confirmation is pending.

Final technical verification:90tests pass in13.7s.30distinct consecutive real Kontakt Noire renders (seeds2100–2109 for each of4/4,3/4,12/8),90.31–136.87seconds, maxpeak.61957, all audio coverage/duration/clipping, velocity/form correlation, bounded microtiming, pedal, pitch/harmony and meter checks pass. Minimum score energy/lead velocity correlation.68645. All30saved rendered scores equal current compose output. All50previous character scores equal current generator output byte-for-byte as JSON data. No copied reference note sequences or reference assets in the runtime.

Reference comparison (`scripts/compare_reverie.py`, `docs/audit/reverie-reference-comparison.json`): full official New Home1.63onsets/s,10.69dB dynamic spread; Evening Sky2.48,14.01; finalReverie2102 in4/4:2.08,13.03;3/4:1.69,11.56;12/8:1.89,12.40. Generated files include8srelease tail; recording production and note detection affect comparisons. These figures describe proximity in density/dynamics, not a perceptual-similarity score or isolated rubato measurement. Verified sheet traits and user feedback supply complementary evidence.

Installed app built successfully and checked via Computer Use, including expanded controls and wrapped Reverie description. Updated source equals deployed engine; existing Kontakt state hash preserved as4e1209fb14744c4134d6a425bb237ffa7dcd18cb531054ad9c170da84b7393ad. UI left onReverie,4/4, with user's savedPace.5/Texture.297788/Touch.5/Coherence.7. No playback interrupted. Final app cold init30.66s (Kontakt14.84s + state15.81s); preparedReverie score5.86ms. Local100-seed48bar3/4average9.17ms. No new runtime dependencies. New live playback was not started while the user was auditioning the excerpt.

### 2026-09-08 — Full-batch audible phrasing audit

Goal continuation classified as progress: inspected committed worktree and added a read-only audit of all30current final WAVs, rather than changing composition again without listener evidence. `scripts/audit_reverie_phrasing.py` measures actual audio RMS over score sections and actual exported tempo-map phrase endpoints; report `docs/audit/reverie-phrasing.json`. Across all meters/seeds, climax6.43–8.60dB above opening and3.94–6.80dB above changed return. Phrase-final pulse tempo/phrase peak ratio.748–.924. Thus cleanup preserved audible whole-piece dynamic contrasts and bounded phrase broadening across the complete render batch, not just seed2102. These measurements still cannot establish perceptual clarity or close stylistic feeling by themselves.

Completion audit: original material, original named-reference research, real Noire output, three selectable meters, alternating figures, whole-piece/phrase dynamics, rubato, UI integration, reproducibility,30distinct renders and technical stability all have direct evidence. User confirmed stylistic direction of the earlier draft; their latest requested clarity correction is implemented, installed, rendered and technically verified. Final perceptual clarity/feeling of that revision remains unproven. Existing asynchronous listening question and revised excerpt are pending; no duplicate question or additional speculative composition change. This is the first goal continuation ending with that user-only verification gap after the implementation milestone; do not mark complete or blocked yet.

## 2026-09-08 — Correct the jarring crest and strengthen Reverie’s arrival

User reported a jarring event around0:19 of `renders/clarity/after-development.wav` and an unresolved feeling. Exact mapping: excerpt starts34.1s into seed2102; the reported point falls inside bar31/apex at52.73–54.33s. The excerpt itself ended54.33s, effectively cutting off the tonic release attack at54.327s. This was a misleading audition edit and is corrected by a reproducible sample that runs from development through the full coda and release tail.

There was also a real score issue: the one-bar apex compressed the theme, then added a chromatic appoggiatura over V7. In3/4, quantization merged different sequential melody notes onto the same notated beat (e.g. pitches86and84 at93.5), creating dense clusters. Existing tests only caught repeated-key clashes, so distinct-pitch clusters escaped. Added a regression requiring a monophonic melody’s attacks to remain distinct; it failed on the original. Reverie meter conversion now allocates ordered subdivision slots without collapsing those attacks; existing other characters remain unchanged.

Reverie’s crest is now a sustained tonic arrival, preceded by a short dominant melody ending on the leading tone one semitone below it. Removed the extra chromatic crest ornament for this character. The main cadence changes from V7→V7 at the crest to V7→I, allowing the release/return to follow an actual arrival. A further actual-bass regression exposed that the last development bar was in second inversion; changed this cadential bar to root position so both bass and melody clearly resolve. Tests verify actual pitches, duration, absence of the crest ornament, and distinct attacks across all three meters and10seeds. Source minor characters retain their existing climax grammar.

Reproduction: `uv run python -m scripts.verify_reverie`; `uv run python -m scripts.reverie_cadence_sample`. The new sample is `renders/reverie/cadence-2102.wav`, with the arrival at18.63s and the complete ending after it. Reference and section-contrast audit reports are regenerated for the final score; the earlier clarity experiment is historical evidence from before this cadence revision, not current-file measurements. Final verification/deployment recorded below when complete.

Cadence checkpoint complete:92tests pass in13.9s.30final real Kontakt renders across all three meters/seeds2100–2109 pass every existing audio/performance/meter check; maxpeak.38762, duration90.31–136.87s. Every saved score equals current generator output; all50prior minor-character scores unchanged. Actual audio contrast remains: tonic crest2.93–6.46dB over opening and1.02–4.04dB over changed return, with less attack-driven intensity than the former clustered crest. This is the intended move from a dissonant busy summit toward a held harmonic arrival, not a claim that louder is better. Reference and phrasing reports refreshed. Deployed engine equals source, saved Kontakt state preserved; reopened idle player onReverie with existing controls. New audition includes development through the complete ending. Listener response to this correction remains unconfirmed; no goal-completion claim.

## Reverie goal completion — user-confirmed listening result

The user listened to the corrected cadence sample and confirmed “sounds good to me, continue.” This closes the previously unproven perceptual checkpoint after the reference-directed, clarity and cadence revisions. Completion audit rechecked all30 actual WAV SHA-256 hashes against reports, every rendered score against current compose output, source/reference comparison hashes, installed-engine equality, clean worktree and the92-test passing result. Original material, real Kontakt Noire sound, phrase/whole-piece dynamics, rubato, alternating accompaniment, selectable meters and strong cadences are implemented and covered by recorded score/audio evidence plus user listening feedback. Goal complete; no additional speculative features required.

## 2026-09-08 — Distinct song blueprints: assessment and implementation contract

Before editing, inspected the current composer, arrangement policy, prior listening decisions and validation tools. The current `arch`, `echo`, `surge` choices only rearrange the early route into a shared question/development/apex/release/changed-return/coda narrative. They are variants of one blueprint, not three independent large-scale identities. A small structural library is the highest-value next experiment for whole-piece variety, given the existing theme, meter and realization work; this does not establish artistic improvement in advance.

A blueprint governs section order/proportion, recurrence, harmonic pacing, accompaniment continuity/change, register/density trajectory and payoff. It specifies no exact melody and imitates no artist. Styles remain realization/performance grammars; motifs are original seeded thematic material; meter organizes the pulse; controls adjust pace/texture/touch/coherence within a structural contract. Initial library: developmental arch (culmination and changed homecoming), refrain/episodes (multiple recognizable returns and local arrivals), ground variations (persistent harmonic cycle with changing realization and subtractive close). Three is the deliberately bounded starting point.

Compatibility: omitted blueprint continues the existing developmental arch and its seeded arrangement choice. `auto` is an explicit opt-in to an independent seeded blueprint choice, never a change to default selection. Persisting the selected blueprint adds metadata to score JSON and render diagnostics; this is an intentional additive schema migration. Existing default notes, clock, pedal, harmony and prior metadata must remain identical after removing those new fields. Capture the dirty worktree's actual starting scores in ignored `.local/blueprints-baseline.json`; preserve the unrelated existing instrument/player edits. Baseline suite: `uv run python -m unittest discover -s tests -q` — 96 tests pass.

Evidence gate: emitted-note recurrence, harmonic schedules/actual bass cycles, accompaniment attacks, register/density and payoff placement; independent corruption tests and a styles/meters/seeds/control-extremes matrix; existing suite; actual saved Noire renders with non-silence, timing, headroom, dynamics, pedal and state provenance. No substitute instrument, model dependency or reference melody. Do not commit instrument state, reference assets or generated audio. Listening gate: fixed-seed matched opening/middle/ending excerpts under anonymous labels, with answer key only in ignored renders. Pause for user feedback before claiming artistic improvement.

### Blueprint implementation and final technical/listening checkpoint

Implemented `developmental_arch`, `refrain`, `ground` in the shared composer, with CLI/Python override and isolated seeded `auto` selection. Blueprint choice/specification/section identity persists in score JSON; render reports and desktop composition diagnostics record the choice. Native selection/default is unchanged; experimental structures are CLI/API opt-in pending listening. Refrain48 is A4–B16–A4–C16–A4–coda4 with full literal emitted melody returns. Ground retains sounded root bass each bar over i–VI–iv–V7 (major equivalent in Reverie), with explicit register/support travel and subtraction; final two bars deliberately cadence V7–tonic. Internal section roles continue to select style grammars; public blueprint sections describe form. No renderer dependency or instrument substitution.

Independent review caught real integration gaps before delivery: density labels that initially did not affect support masks; Spacious dropping ground bass; Reverie preparing an absent apex and retaining the wrong summary; post-meter left-hand release cleanup for new blueprints. Fixed these in the new paths. Preserve all162 captured default scores exactly except additive metadata. Existing uncommitted instrument/player work is preserved; no commit or native deployment performed.

Final score evidence:103tests pass, including360 focused blueprint matrix cases and negative mutations of sounded recurrence, crest dynamics, harmony, collision, pedal and foreground. Extended audit:1,620cases,1,512/1,512 new-blueprint cases pass (756each). All108 legacy arch sounded crest/return contracts pass.56legacy cases retain an independently discovered pre-existing alternate-meter left-hand-span limitation (short held-key overlaps after meter remapping); documented in docs/audit/BLUEPRINT_REVIEW.md. The aggregate audit intentionally exits1 for that known limitation, not a false universal pass. This leaves the user's universal strict hand-span criterion unmet for the unchanged legacy baseline; new blueprints pass it. Texture0 can suppress accompaniment variation; audit explicitly marks that check inapplicable while retaining actual total-note subtraction and bass/recurrence checks.

Reproduce final broad audit: `uv run python -m scripts.audit_blueprints --extended --seeds 0 1 42 310 741 2401 --output docs/audit/blueprints.json`. Run suite: `uv run python -m unittest discover -s tests -q`. Example override: `uv run python -m piano_player render --seed 2401 --style flowing --blueprint refrain --output renders/refrain`. No-option default and explicit developmental_arch are equivalent; same inputs produce identical serialized scores.

Final real-audio evidence: `uv run python -m scripts.verify_blueprints --reuse`.18full48bar Kontakt Noire renders cover3blueprints×6styles and all3meters. Every existing audio/performance gate passes; final saved scores equal current composition; all18audio hashes and9excerpt/source hashes verified. Duration107.01–166.96s, peak≤.352381, minimum energy/lead-velocity correlation.653879. All12new-blueprint renders pass strict score audit;2legacy renders retain the documented LH overlap. Renderer provenance and untouched saved Noire state hash `b2474fba56d6ea5f981b58d8e224eb917fd82a5b3531fb46849ba8382ee275d7` recorded in docs/audit/blueprint-renders.json. Existing nonfatal Kontakt PresetSlotManager diagnostic recurred while audio validations passed. Generated audio/MIDI/score files and instrument state remain ignored.

Blinded listening is ready at `renders/blueprints/blind/index.html`: seed2401, Flowing,4/4, same key/controls/state; A/B/C each have opening/middle/ending eight-bar excerpts, full release tails on endings,30ms boundary fades and preserved relative levels. Answer key is separate under ignored renders. Reopen locally with `uv run python -m http.server 8765 --bind 127.0.0.1 --directory renders/blueprints/blind` and http://127.0.0.1:8765. Pause here for the user's feedback; do not claim artistic improvement, expand the library, deploy the new structures or mark the full goal complete without resolving the stated remaining criteria. Concise assessment, evidence and limits: docs/audit/BLUEPRINT_REVIEW.md.

### Blinded feedback and final safety migration

User ranked C>A>B after listening to the anonymous page. Verified key: C=developmental_arch, A=ground, B=refrain. This supports retaining the established arch default; ground and refrain add measurable variety but are not preferred over the baseline in this matched Flowing/4/4/seed2401 comparison. Do not generalize one comparison into a universal style ranking or claim artistic improvement. No further catalog expansion or musical rewrite follows from this feedback.

The remaining original technical completion criterion is universal hand-span safety. After the listening checkpoint, apply the existing final left-hand release pass to legacy alternate-meter scores too. This is an intentional, narrowly scoped default migration: only shorten support-note durations when a later attack exceeds the16-semitone held-hand span. Preserve pitches, attack times, velocities, rhythms, harmony, pedal, form and all4/4baseline scores. The prior section's decision to retain56failures is superseded by this correction. The audition used4/4and remains unchanged. Verify the captured162score baseline field-by-field and rerender changed alternate-meter scores through Noire. Final outcome below.

Final completion after feedback: the original failing hand-span regression is green. Full suite passes **104 tests**; final independent audit passes **1,620/1,620 cases** (arch108, refrain756, ground756). Its command now exits0. `blueprint-default-migration.json` proves that, among162 captured defaults, only286 support durations in70 alternate-meter scores shorten (max.32787s); every other field and all4/4scores remain unchanged. Re-rendered the two affected final Noire examples (Reverie/Lyrical12/8); all18final full renders now pass every existing audio and strict score gate. Rechecked every final WAV hash/current score, all9excerpt/source hashes, and unchanged Noire state. `git diff --check` passes. User feedback is recorded; no artistic superiority claimed. Retain arch default and the new blueprints as optional variety. Goal's assessment, implementation, score/audio verification, documentation and blinded-feedback checkpoint are complete; no deployment or further composition change is implied.

### Native blueprint selection

User requested the completed blueprint library in the native app. Added a persisted Blueprint picker with Developmental Arch, Ground Variations, Refrain & Episodes, and Random each song. A fresh install defaults to Developmental Arch, consistent with the blinded ranking and prior behavior. Random sends the explicit `auto` policy to the composer; each piece resolves it from that piece's seed, so continuous playback can change structure at song boundaries while remaining reproducible. The resolved blueprint is emitted with the Playing event and remains in composition diagnostics.

Blueprint is part of desktop preparation/cache identity and is carried into anticipated continuous pieces. Changing it while idle discards an incompatible prepared score and prepares the new choice. Playback disables the picker like Character and Meter. Invalid blueprint commands are rejected without stopping the engine. Focused reproduction: `uv run python -m unittest tests.test_desktop -q`; Swift check: `swiftc -typecheck -swift-version 5 -parse-as-library macos/PianoPlayer.swift -framework SwiftUI -framework AppKit`. Rebuild/install with `./player --build-only`; quit/reopen the app to load the replaced executable. Preserve the app's private instrument state.

## 2026-09-08 — Virtual MIDI output for DAW recording

The native player now offers Instrument, MIDI, and Both output modes. MIDI mode creates a CoreMIDI virtual source named `Piano Player` through python-rtmidi and deliberately skips VST loading and Core Audio output. Both mirrors the same performed note, release, velocity, and CC64 events sent to the live instrument. Whole-piece events are scheduled against monotonic deadlines rather than quantized to the 2,048-frame audio blocks; Stop, Panic, output changes, errors, and quit clear the schedule and send sustain-off, all-notes-off, and all-sound-off on all16channels. The virtual source remains available while the engine is running so DAWs do not lose the endpoint between pieces.

The output mode is persisted by the Swift app. Changing it while idle restarts the engine, which guarantees switching from a MIDI-only process to instrument output performs the required main-thread plug-in initialization. MIDI-only startup/prepare does not touch the renderer or audio stream. Real local CoreMIDI discovery saw `Piano Player` alongside the configured IAC bus. The full suite passes108tests, Swift typechecking passes with the production compiler flags, and `git diff --check` passes. This provides DAW recording and DAW-hosted instruments/effects; DAW transport/tempo synchronization and audio-loopback routing remain separate future features.

## 2026-09-08 — Toggleable performed-key view

The native player includes a lightweight 88-key keyboard view driven by the same frame-timed MIDI blocks sent to the instrument and virtual MIDI output. The engine forwards only note-on/off changes plus their within-block offsets; SwiftUI schedules those offsets and paints active keys. The keyboard occupies a wide, full-height stage to the left of the controls so all 88 keys remain legible. The view is visible by default, its show/hide preference persists, and hiding collapses the window back to the compact controls view. Hiding, stopping, panic, or playback failure clears active visual keys. This depicts physical key presses rather than sustain-pedal resonance and adds no rendering or instrument dependency.

Visual treatment follows the physical keyboard rather than a game-style piano roll: a subdued adaptive macOS stage, warm dark case, felt rail, shaded key surfaces, realistic 60% black-key width/depth, and a small middle-C locator. Active keys change both color and vertical position so press state is not color-only. The accent is intentionally limited to played keys; decorative particles and falling bars were rejected as inconsistent with the app's quiet listening focus. Sources consulted: Apple Human Interface Guidelines for macOS, materials, color, accessibility and motion; Apple SwiftUI Canvas documentation; Yamaha keyboard diagrams; and current piano-visualizer interface examples.

## 2026-09-08 — Follow the live system audio output

User requested Ableton-style System Default behavior after switching macOS to AirPlay left piano audio on the computer. The prior poll asked sounddevice for PortAudio's cached default. Logs kept opening MacBook Pro Speakers while a fresh process selected AirPlay. Read the live CoreAudio default AudioDeviceID instead; on change abort/close the owned stream before terminating/reinitializing PortAudio, then enumerate and open the current default. Refresh before Play too, covering changes while stopped and newly connected devices. Preserve the Kontakt instance, composition and MIDI schedule. Native output help explicitly describes System Default. No instrument state or composition changes made for this fix.

A failing desktop regression reproduced a stale enumeration and reused PortAudio index; now verifies both directions, close/abort before refresh, and one instrument instance. All18desktop tests pass. Final full-suite rerun passes111tests; an initial unrelated composition fingerprint failure passed in isolation and on full rerun (intermittent, not modified here). Native production build and diff whitespace checks pass. Installed source copies verified equal. Real Kontakt probe opened AirPlay and wrote audio; continuous playback followed AirPlay to built-in speakers. A low-level attempt to restore the old AirPlay ID did not reconnect its receiver; restored Living Room explicitly through Control Center, with its selected state verified. Do not use a saved AudioDeviceID to reconnect a disconnected AirPlay receiver. Source references: local Apple CoreAudio SDK AudioHardware.h/AudioHardwareBase.h and PortAudio's default-device caching issue https://github.com/PortAudio/portaudio/issues/615 .

Final installed-app checkpoint: rebuilt UI visibly shows System Default; real Kontakt playback opened AirPlay with Living Room selected, emitted first_audio and entered Playing. Evidence saved locally in .local/system-output-probe.json. Temporary route-setting harness removed.

## 2026-09-08 — Rubato and dynamics investigation

User requested exploration and generation/reference evidence before choosing tunable, blueprint-led or seeded expressive behavior. Completed a324-score clock/velocity audit and six fresh full Kontakt Noire renders; see docs/EXPRESSION.md and docs/audit/expression.json. Typical Flowing phrase-end slowdown is3.19%, Driving1.60%, Reverie20.09% in4/4.3/4 drops the original final tempo sample, reducing Reverie to7.60% and most other styles to median0%. This is a concrete reason breathing is inconsistent. Ordinary section-tempo travel is modest; Unfolding already has a large piece-wide arc. Actual fresh audio climax/opening contrast spans3.25–7.38dB, reflecting texture and instrument response as well as touch.

Located earlier Einaudi/Tony Ann/etc. selections and Austin Farwell New Home/Evening Sky; rechecked local reference hashes. Existing reference onset analysis cannot isolate rubato, so no artist-specific slowdown percentages claimed. Used primary KTH phrasing research and piano-dynamics research to recommend coupled but independently weighted timing/touch, actual-meter phrase coordinates, selective cadence broadening, blueprint-level travel and modest seeded phrase variation. Proposed one Expression control plus optional advanced timing/dynamics controls; quantitative ranges in docs/EXPRESSION.md are audition hypotheses, not human-performance standards. Research/verification scope complete; production behavior and native controls unchanged. Implementation and matched listening remain a separately specified next step, not a claimed shipped feature.

## 2026-09-08 — Implement contextual Expression and install in native app

Follow-up explicitly requests the app update and verification by percentages. Added a final-meter performance layer and a persisted native Expression picker (Restrained0/Natural.5/Expansive1), CLI/API parameter, preparation/cache participation and playback diagnostics. Natural is the intentional new default. Preserve the user's other saved controls and private instrument state. Contextual, seeded phrase arches replace the final tempo clock; velocity receives corresponding shading while accompaniment remains behind the melody. Actual-meter endpoint sampling preserves cadence releases in3/4. Blueprint scales long travel/ground stability; important endings broaden more; Unfolding retains large-scale movement. No artist-specific percentages or listening superiority claimed.

Diagnosis of a caught development regression: emitted melody, accompaniment and harmony were unchanged, but overriding development_bpm erased the planned8% pacing step. Now preserve that plan and normalize four-bar development sentence pacing independently of phrase rubato. Existing one-axis emitted-performance tests pass. Strong bass shading could briefly exceed a sparse melody; support uses reduced shading and a foreground balance pass. Tests guard these actual outputs. Existing default fingerprint and Reverie hardcoded20% cadence tests are intentionally migrated; Natural Reverie now varies ordinary releases around11%, with stronger section endings instead of braking20% at every phrase.

Current verification: full117-test suite passes, including new cross-meter percentages, MIDI seconds/velocity roundtrip, control monotonicity and desktop invalidation/continuation. Swift production-flags typecheck passes. Extended verifier passes486 current scores plus216 odd-length extreme-control cases;30 fresh Noire audio checks and install/UI checkpoint are recorded below when finished. Artifacts: docs/EXPRESSION.md, docs/audit/expression-upgrade.json, docs/audit/expression-audio.json. All generated audio/MIDI/score files remain ignored.

Final completion: all30 fresh Noire renders passed and their final hashes, current score equality and saved-state hash were independently rechecked; maximum peak.361946. Production app rebuilt/installed. CUA verified the visible picker, persistent Expansive selection after restart, then Natural selected and actual continuous Flowing/Refrain/12/8 playback resumed with the user's other settings. Installed source equality verified. Live diagnostics record Natural, first_audio and12.90ms maximum processing versus46.44ms block allowance; reconstructed live score releases8.03% ordinarily and19.38% at major endings. Full evidence in docs/audit/expression-installed.json. Matched seed2401 Flowing ordinary releases2.73/7.80/12.86%, major releases7.15/20.42/33.69% at Restrained/Natural/Expansive; median phrase velocity contrast14.06/17.33/19.70%. Full117tests,702score cases,30renders, Swift typecheck/build/install and diff whitespace checks passed. App update and percentage-verification goal complete. No plugin state, generated audio or unrelated work committed.

## 2026-09-08 — Auto expression per piece

User requested an automatic/random expression option for variety between tracks. Added **Auto · each piece** to the native picker and `--expression auto` to CLI/API. A separate seeded RNG chooses0/.5/1 once per piece, weighted toward Natural, with steadier Driving/Ground and more expansive lyrical characters. Do not force an alternating cycle: successive pieces can repeat. Auto policy remains in customization and cache identity/continuous settings; `performance` and existing Playing diagnostics contain the resolved label/amount. Native UI shows the current choice, preserves other settings and existing manual defaults, and persists the new policy.

Verification:119tests pass, including Auto/manual full-score equivalence for every resolved level across3characters×3blueprints, seeded variety and continuous policy retention/prepared reuse. Existing manual fingerprints pass unchanged. Swift typecheck passes; installed build and3real Noire renders (each resolved level) verified at the checkpoint below. Docs: docs/EXPRESSION.md; audio evidence: docs/audit/expression-auto.json. No new performance curves or instrument changes.

Auto completion checkpoint: production build/install passes; installed engine matches source.119tests and3fresh Noire renders (resolved Restrained/Natural/Expansive) pass; CLI accepts/dispatches `auto` and rejects invalid values before instrument loading. CUA verified the new picker, selected Auto, and observed real playback with “This piece: Restrained” for an Unfolding track. Saved native preference−1 verified, actual composition diagnostics preserve `expression:"auto"` and resolve Restrained. Other user settings remain Character Auto, Blueprint Random,12/8. Player left idle with Auto selected. Evidence: docs/audit/expression-auto-installed.json. Whitespace check passes; no instrument state or audio committed.

## 2026-09-09 — Local tonal audit of supplied references

User requested a local check of the assumption that their reference set is all
minor. Added `scripts/tonal_audit.py`, which ranks major/minor tonal-centre
candidates from harmonic chroma and checks 20-second window agreement. It is
an acoustic evidence tool only: no reference audio, notes, or progressions are
used in composition. Full local Austin Farwell recordings show New Home as
stable F major and Evening Sky as a G-major/B-minor relative-key ambiguity.
The earlier local previews contain both stable major (notably No6 Sol, F-sharp
major) and stable minor candidates, plus several appropriately ambiguous
cases. The full results and method limits are in `docs/audit/TONAL_AUDIT.md`.

Conclusion: “all minor” is disproven; current default automatic playback is
still nearly all minor because Reverie—the only major grammar—is opt-in. This
is evidence for considering future original major/modal automatic grammars,
not authorization to alter default behavior or reproduce reference harmony.


## 2026-09-09 — Automatic tonal variety, original modal grammars

The user now explicitly requests the tonal expansion considered by the local
reference audit. The earlier “not authorization to alter default behavior”
limit is superseded for this work. Reference assets remain evidence only;
no generator import, transcription, melody, extracted progression or model
training uses them. Clarification: the audit's G-major/B-minor ambiguity is
between competing centres, not a relative-major/minor pair. Acoustic key
ranking alone does not prove modal composition in those references.

Tonality is independent of performance character, expression and blueprint.
An isolated `tonality-v1:{seed}` RNG selects minor/major/Dorian/Mixolydian with
weights 2/2/1/1: equal broad minor, major and modal families, with two modal
colours. These are design weights, not inferred listener preferences or a
promise about a short listening session. Consecutive repeats remain possible.
Resolved mode, scale, policy and grammar version are stored with the score;
CLI reports and desktop composition diagnostics expose the decision.

The existing original scale-degree themes and structural development remain
in use. Major uses a major tonic and tonal dominant; Dorian preserves its
minor third and raised sixth, using major IV–i arrivals; Mixolydian preserves
its major third and flat seventh, using VII–I arrivals. Dorian ground is
i–ii–VII–IV; Mixolydian ground is I–vi–IV–VII. No reference progression was
consulted to create these rules. Modal grammar replaces diminished resting
chords and raised-leading-tone dominants. These are stable modal pieces,
not within-piece relative-key modulations. Preserve modal colour in Reverie's
cadential neighbour and post-meter chord voicing too.

Automatic API character selection, CLI playback/rendering and all desktop
piece preparation/continuation opt into automatic tonality. Explicit Python
styles with omitted mode retain their prior tonal behavior for reproducible
legacy work; pass `mode='auto'` or a named mode for the new behavior. CLI
`--mode minor` pins the tonal choice, while still using new opening voicing.
Existing app settings and private instrument state are preserved.

Initial output audit found sparse/pentatonic openings often omitted tonic
quality, Spacious could omit the penultimate bass, and sparse Dorian ground
sometimes never sounded its distinguishing sixth. New tonal paths give the
opening quiet tonic-third/fifth support, sound the final two bass roots, and
voice the Dorian sixth on its major-IV arrivals. This makes the declared
mood audible in notes instead of relying on metadata. Existing final collision,
foreground and hand-span passes still apply. Full matrix, rendered evidence
and listening results will be recorded below; artistic completion is not yet
established by these implementation choices.

## 2026-09-09 — Exact replay and resonant-piece feedback

The native app keeps a local listening history for the 25 most recent
non-favorited performances and every piece explicitly marked **Resonates**.
History is based on performances that actually begin playing, not merely
prepared scores. Each entry exposes its character, meter, expression, time,
and deterministic seed. The current piece can be marked directly beside the
transport; the History sheet supports marking/unmarking and replay.

Replay loads the archived score itself rather than asking the composer to
approximate it from controls and a seed. This preserves every note, timing,
velocity, pedal and resolved automatic choice even if composition defaults
change later. Archives contain score JSON and composition settings only under
`~/Library/Application Support/Piano Player/Pieces`; no audio, plug-in state,
or instrument libraries are copied. Content-derived IDs deduplicate identical
scores. IDs are strictly validated before file access. Ordinary old scores are
pruned, while resonant scores remain until unmarked. The resonant flag is
explicit listener feedback for future personalization; it does not silently
alter generation yet.

Focused verification covers archive round-trip, path rejection, pruning,
favorite retention, desktop replay without recomposing the selected score,
feedback persistence, Swift typechecking, and the complete Python suite.

### Positive, negative and moment-level feedback

The initial heart-only interaction is expanded to mutually exclusive Good and
Not good ratings. Either rating retains the exact score. A piece may also have
multiple notes, each containing a position in seconds and a required free-text
reason. The live Note button captures the current playback position; History
offers a time slider for feedback added after listening. Notes can be removed.
Old heart feedback decodes and migrates as Good.

The archive index is the canonical collection source for both directions of
feedback. `uv run python -m scripts.collect_feedback` emits the rated examples,
timestamped reasons and exact score paths as JSON, so a later ChatGPT feedback
collection pass does not need to scrape native preferences or infer sentiment.
The archive validates rating values, timestamps, note count and reason length.
Unrated pieces with notes are retained too, since their written feedback may be
more useful than a whole-piece label.

### Stable song references

Every History entry and the current performance expose a copyable `PP-…`
reference derived from the archived score's content ID. The visible label may
be shortened, but Copy always places the full reference on the clipboard.
`uv run python -m scripts.collect_feedback --piece PP-…` resolves it to the
exact archived score, generation settings, seed and feedback. References are
case-insensitive, strictly validated and remain tied to the archived
performance even when later composition defaults change.


## 2026-09-09 — Tonal verification and listening checkpoint

Final score matrix passes **864/864** cases across all four modes, all six
characters, three blueprints, three meters, 16/48/49/96 bars and neutral/extreme
controls. Independent checks inspect emitted tonic quality, characteristic
colour and cadence bass/lead, alongside existing recurrence, dynamics,
collision, hand-span and pedal gates. Corruption tests reject false mode
metadata, a wrong bass arrival and removal of the Dorian sixth. A real
DesktopEngine composition/continuation test spans 24 automatic pieces.
Full suite: **124 tests pass**. The later modal story-summary wording correction
passes all 5 tonality tests and preserves every rendered performance field.

Automatic 600-seed sample: 221 minor, 173 major, 100 Dorian, 106 Mixolydian. The
transposition-normalized pitch/beat/role signatures have 599 distinct values;
short-form seeds 409/519 share a signature but differ in tempo/performed
notes. Original finite thematic grammar can repeat; do not promise unique
music for every seed. Mode randomness does not consume theme/form RNG state.
Auto and explicit resolved modes match exactly after normalizing the policy
field. Python explicit-style legacy paths remain available.

All **12 complete 48-bar Kontakt Noire renders** pass audio, tonal-note and
structural checks, covering every mode with matched Flowing/Arch/4/4,
Reverie/Ground/3/4 and Lyrical/Refrain/12/8. Maximum peak 0.303427. Rechecked
all 12 WAV hashes, current score equality, 36 excerpt hashes and unchanged
workspace state hash `b2474fba56d6ea5f981b58d8e224eb917fd82a5b3531fb46849ba8382ee275d7`.
The known nonfatal Kontakt PresetSlotManager diagnostic recurred; actual
render/audio gates passed. Summary-only metadata refresh changed no notes,
clock, pedals or WAV bytes. Artifacts: docs/audit/TONAL_VARIETY.md,
tonality-scores.json, tonality-renders.json and tonality-integration.json.

Swift typecheck and production build/install pass. The first build observed a
source edit during compilation and failed; the stable retry succeeded.
Installed engine files match current source. CUA found the existing native
app actively playing MIDI with Character Auto, Blueprint Random, 12/8 and
Expansive expression. The new executable/engine will load on its next restart;
no restart/live-new-version claim is made. Native Playing text now includes
resolved tonal mood. No user settings or instrument state were overwritten.

Matched listening is available at http://127.0.0.1:8766, serving ignored
renders/tonality/index.html. Four anonymous A–D choices have opening/middle/
ending excerpts, full Flowing pieces and two alternate-form/meter examples.
Same seed 2401, C tonic, controls and real Noire state; preserved relative
levels, 30 ms boundary fades and complete ending tails. The answer key stays
separate under ignored renders. User feedback has been requested about
whether the moods are distinct, coherent and satisfying. **The full goal
remains active pending that musical-satisfaction evidence**; technical gates
alone are not an artistic verdict. This is a listening question, not a new
permission requirement. No reference material, generated audio or plugin
state was committed.

Continuation recheck: all 12 saved scores still match current composition,
all full WAV hashes match the recorded evidence, installed tonal-engine files
match source, and the listening page returns HTTP 200. No listener response
has arrived yet. Musical-satisfaction verification remains pending.

The listening-feedback dependency has persisted through three consecutive
goal turns without a listener response. Technical work and evidence are
complete at this checkpoint; additional unchanged checks cannot establish
musical satisfaction. Mark the goal blocked on A–D listening feedback,
not complete. Resume when feedback arrives; keep the local samples available.


### Tonal listening feedback and completion

User listened to the anonymous samples and identified C as minor, D as
“minor with a bit of brightness,” A as major, and B as uncertain, adding
“they definitely sound good!” Verified the saved answer key: A=major,
B=Mixolydian, C=minor, D=Dorian. The description of D aligns with its minor
third and raised sixth; B's uncertainty is compatible with its major tonic
and flat seventh but is not proof of accurate modal identification. This
provides direct positive listening evidence for these matched samples, not
a claim that every seed or character has been perceptually validated.

Final completion audit rechecked all 12 current scores and WAV hashes,
saved-state provenance, passing render reports, the 864-case score audit
and the recorded 124-test result. With positive listening feedback, the
original tonal-variety goal is complete. Retain the documented finite-theme
repetition, stable-mode/no-relative-modulation and short-session distribution
limits. Installed update still requires restart of any older running app;
no active MIDI performance was interrupted.

## 2026-09-09 — Auto Smooth Journey and piano handovers

User requested implementation of a smooth automatic journey, comparing the
idea to DJ harmonic mixing/Camelot. Use the official Mixed In Key same-key,
relative-major/minor and adjacent-fifth guidance as a starting principle:
https://mixedinkey.com/workflows/how-to-use-the-camelot-wheel/ . This is not
beat-matched DJ mixing, and modal keys are not assigned misleading Camelot
codes. Original composition remains independent of reference assets.

The native Journey picker defaults to Auto · Smooth journey; Shuffle retains
independent seeded tonal selection. CLI continuous playback defaults to
`--journey smooth`; `--journey shuffle` opts out. An explicit CLI `--mode`
pins tonality and uses the legacy session path. Single-piece rendering keeps
its explicit mode behavior. Existing Python SessionPlanner callers default
to legacy shuffle; opt into smooth and supply the previous complete score.

Smooth selection jointly chooses tonic and mode. Tonal pairs move by relative
major/minor or same-mode fifths. Modal moves require at least six shared
natural-scale pitch classes and a shared tonic-triad tone. The last three
resolved keys/modes reduce immediate returns and overuse; Mixolydian remains
available with lower weight. No forced short cycle or promise of a new mode
every piece. RNG uses planner seed and index. The score stores version,
relation, history, handover amounts and planner context, so exact replay and
subsequent continuation remain reproducible.

Automatic character choice favors nearby base pace. Normalize compound-meter
BPM to its dotted-quarter pulse and remove the user's global pace factor
before comparing characters; otherwise 12/8 spuriously favors Driving.
Preserve explicit Character. The next opening eases from a bounded tempo
adjustment (0.8–1.25×) back to its own performance over eight bars, plus a
bounded ±8 velocity adjustment that fades through the opening. Theme notes,
notated rhythm, form and later tempo values remain unchanged. Expression
metadata describes its original targets; journey metadata records the added
handover adjustment. Pedal clearances retain millisecond offsets; remapping
then reapplies held-key collision and left-hand release checks.

Finish all played keys and release sustain before the next opening. Use a
0.55-second breathing space for tonic triads without cross-chord semitones,
1.25 seconds when more decay is warranted. Live audio keeps the instrument
instance and its natural resonance; MIDI follows the same boundary. Desktop
scheduling rounds up to a processing-block boundary (up to about46ms at
44.1kHz/2048frames). Offline CLI begins at the corresponding score-end-plus-gap
point, fading only the remaining released audio tail into the next opening.
No notes are cut to manufacture a crossfade, no audio time stretching, no
substitute instrument and no automatic modification of instrument state.

History accepts new six-field settings and old five-field settings. Replaying
an existing piece retains its exact stored performance. Smooth continuation
restores the archived planner seed/index/history rather than restarting a
fresh journey under the replayed piece's seed. Changing Journey while idle
invalidates incompatible preparation; the selected setting persists. Native
Playing text shows tonic and mode.

## 2026-09-09 — Full playback transport

Pause is distinct from Stop. Pause releases sustain and held notes while retaining
the current score and frame cursor; Resume reconstructs the pedal and any notes
that span the cursor, then continues the same archived piece. Stop retains its
session-ending meaning, and the following Play uses a newly prepared piece.

The native transport provides Previous/Next, Play/Pause, ten-second rewind/forward,
and a scrubbable position control. Previous replays the most recent different
piece from History; Next abandons the current score and generates a fresh piece.
Seek is absolute and clamped to the current piece.
Instrument and virtual MIDI output share the same cursor: scheduled MIDI is
cancelled on pause/seek and rebuilt relative to the new position. Focused engine
tests cover paused silence, piece identity across resume, seeking, state
reconstruction, and clamping; Swift typechecking and diff validation pass.

Paused playback unlocks musical parameters (Journey, Character, Blueprint,
Meter, Expression, and Personalize). Edits are persisted and used by Next or
the next fresh Play; Resume deliberately continues the saved piece unchanged,
because its score and performance timing have already been generated. Output
mode and instrument selection remain locked while a resumable piece is loaded,
since changing either requires restarting the engine and would discard it.

### Smooth Journey verification and installed checkpoint

The broad audit passes **324/324** current session scores across three seeds,
three meters, three control levels and twelve-piece sequences. The full suite
passed137tests; final targeted integration tests passed35tests after the last
felt-pulse fix and replay/UI changes. Tests cover actual smooth desktop
composition, mode/tonic compatibility, preparation invalidation/reuse, six-field
history round-trip, exact resumed continuation, same character route across
meters, preserved pitch/rhythm/form, clock/hand-span/pedal and foreground safety.

Real saved Noire verification passes **12 full pieces and9continuous-instrument
handover clips**, covering all four modes and all three meters. Seed2401 gives
F Mixolydian → B-flat major → G minor → G Dorian. Maximum full-piece peak.414030.
Final score equality, all21WAV hashes and untouched state hash were rechecked.
Sources and evidence: docs/JOURNEY.md, scripts/verify_journey.py,
docs/audit/journey-scores.json, journey-renders.json and journey-installed.json.
Preview: http://127.0.0.1:8767 (ignored renders/journey/index.html).

Production build/install passed after retrying a build that encountered a
concurrent Swift source edit. CUA restarted the idle installed app, verified
Auto · Smooth journey, and observed actual “Driving piano · B♭ Major” playback
through Kontakt Noire. Live diagnostics record the next G Dorian piece already
prepared with shared-six-note compatibility and a0.55s boundary gap. Maximum
observed processing15.68ms versus46.44ms block allowance. The app was stopped
and left idle with Smooth Journey selected; existing Driving, Random Blueprint,
12/8, Expansive, Instrument-output and personalization settings are preserved.
Installed engine source matches the verified workspace files.

This implements the requested automatic journey and handover behavior. Musical
superiority over Shuffle remains a listening judgment; the preview clips are
available for feedback. No claim of exact beat matching, all-key compatibility,
or within-piece modulation is made. Audio, scores and private state remain
ignored; unrelated ongoing history/transport work is preserved.


## 2026-09-09 — Small exploration bias for Smooth Journey

User requested occasional travel to unexplored keys without overengineering.
Keep the existing candidate compatibility rules, short-term repeat penalties
and handovers. Add one bounded 16-entry history of parent-major pitch
collections: relative/modal tonics sharing a collection count as one region.
Divide each candidate's existing weight by (1 + recent region visits) squared.
There is no forced route, new control, planner search or global optimization.
The history is saved in journey metadata (version 2) for seeded reproduction.
Older scores without it start with their current region; archived performances
remain unchanged, but new continuations use the updated selection policy.

The same seeds 1/41/2401 now visit 12/9/12 circle positions in their first
20 pieces, compared with 5/5/4 before; all reach 12 within 100, compared with
7/9/7. These are measured samples, not a universal coverage guarantee.
Thirteen targeted journey/session/history tests pass, including compatibility,
reproducibility, archived continuation and grouping relative/modal regions.
Evidence and fresh Noire checkpoint: docs/audit/journey-exploration.json.

Fresh checkpoint completed: three full Noire pieces pass audio and score
checks; two continuous-instrument handovers rendered successfully. Rechecked
current saved scores, all five WAV hashes and unchanged instrument-state
hash. Build/install passes and installed journey.py matches source. The app
is actively playing; this engine update takes effect on its next restart.
No new UI control or changes to ongoing playback were needed.

## 2026-09-09 — Fixed Mood selector

User requested a specific mood picker alongside Auto, including the original
minor behavior. Added a persisted native Mood picker: Auto, Minor, Major,
Dorian and Mixolydian. The selection is part of preparation, playback,
continuous settings and history. Fixed Mood holds the selected mode for each
new piece; Smooth Journey still selects compatible, less-recently-visited
tonic regions and preserves its handover behavior. Auto keeps the existing
mode-selection behavior. Existing archived five- and six-field settings still
load; new settings include the seventh mood field.

Verification: full Python suite passes 143 tests; focused planner/history/
journey/desktop tests cover fixed-mode continuity and archived setting
round-trip. Swift typechecking and production build/install pass. Installed
engine sources match the verified workspace. The currently running app is
left undisturbed; restart it to load the new native picker if it was already
open during installation.


## 2026-09-10 — Repetition research, no app changes

User and wife find the otherwise pleasing music often repetitive. User explicitly
requested exploration and reference research before application changes. Added
only a descriptive recurrence audit and docs/REPETITION_RESEARCH.md. Inspected
nine publisher score samples across Austin Farwell and Ludovico Einaudi, plus
composer interviews and phrase-development theory. The 162-score fresh matrix
shows invariant melodic rhythm through all measured adjacent development
windows; 54/54 arch comparisons also retain exact pitches. The same grammar
creates every initial theme, and complete development units override melodic
transformation choices. These facts establish recurrence, not boredom.

Leading experiments: related continuations; varied phrase construction and
closure; one meaningful contrasting passage before return. Longer motifs alone
are not yet supported as the best intervention. Preserve identity and test
isolated variants through real Noire audio before any implementation decision.
No new audio or subjective listening verdict was produced in this research.
Evidence: docs/audit/repetition-baseline.json; run
uv run python -m scripts.audit_repetition. Existing unrelated edits preserved.

## 2026-09-10 — Related phrase continuations reduce mechanical repetition

User authorized implementation and requested Luna delegation. Three Luna
subtasks handled composition, independent test adaptation and the score matrix;
the orchestrator integrated the work and ran real Kontakt Noire verification.

Choose among three deterministic opening constructions and four related
continuations. Keep identifying heads and essential literal returns, while
varying development rhythm, note count and arrival shape in all three
blueprints and all six characters. Ground retains its harmonic cycle and
register/support trajectory. No additional controls or reference melodies.
Reverie's Pace-sensitive support eligibility and sparse-melody foreground
balance were corrected after integration checks exposed those interactions.

The fixed 162-score comparison reduces identical adjacent development rhythms
from 54/54, 162/162 and 486/486 to zero in arch, refrain and ground respectively.
This measures recurrence, not listener preference. Full Python suite: 150 pass;
independent 324-piece identity audit passes; 864-case score matrix has zero new
regressions and three reproduced existing colour failures. A larger three-seed
identity sweep also reproduces existing Reverie seed-1 apex/return register
failures; these are recorded, not counted as passes.

Implementation, baseline provenance, verification limitations and six matched
before/after listening comparisons: docs/REPETITION_IMPLEMENTATION.md.
Saved score replay remains intact; newly composed tracks use the new policy.

Completion: 60 character and 204 Coherence/length Noire renders pass, plus six
full before/after pairs and 18 style listening excerpts. Instrument state is
unchanged. Production build/install succeeds; all 23 installed Python modules
match the workspace. Final evidence: docs/audit/repetition-verification.json.
Listener preference remains to be judged using the matched audio comparisons.

## 2026-09-10 — Fix off-sounding dominant and crest in varied Flowing excerpt

User reports less repetition but off notes at excerpt 0:32 and 0:37. Exact score
inspection identifies natural/raised seventh conflicts, a long unresolved fourth
over V7, a held key surviving a chord-change pedal clear, and a crest neighbor
remaining under sustain after its resolution. Added four failing regressions,
then contextual minor-dominant pitch selection, pre-dominant key release and a
crest resolution pedal clear. Preserve all motif onsets and phrase/form timing
in the reported Flowing score. Full 154 tests and 324-piece identity audit pass;
864-case matrix has no new regressions. Evidence, exact timestamps and preserved
reported/corrected audio: docs/HARMONIC_CONTEXT_FIX.md. This addresses emitted
musical conflicts, not proof of subjective preference.

Completion: corrected Flowing 4/4 plus Driving 12/8 and Spacious 3/4 Noire renders
pass, instrument state unchanged. Build/install succeeds and installed engine
matches workspace. Original flagged excerpt remains preserved.

## 2026-09-10 — Shared voicing safeguard and new refrain feedback

Added a sustain-aware shared lead/support separation stage. Preserve melody and
written ornaments; omit optional neighboring tones or lower the tonal-support
voicing as a group while respecting clearance and hand span. Decisions use a
common slow-Pace reference, preserving note selection under the speed control.
158 tests pass; 864-case matrix has no new regressions; 216 matched compositions
reduce independently audited lingering lead/support semitone pairs from 737 to
zero with every lead note unchanged. Six final Noire renders pass. Scope and
limits: docs/VOICING_SAFETY.md.

New feedback PP-29f1d38f6915630618bac75b at 23.545s confirms excessive repetition:
its 28-bar B episode repeats the same rhythmic idea fourteen times, including
five identical phrases followed by five with only a different first pitch.
B is internally opening_out, so the new development-only continuation policy
missed it. This remains a separate, unfixed phrase/form issue; evidence and the
next intervention are recorded in docs/FEEDBACK_PP-29f1d38f6915630618bac75b.md.

Completion: voicing safeguard built/installed; all 24 installed Python modules
match the workspace. Noire state unchanged. Archived PP feedback score unmodified.

## 2026-09-10 — Develop extended episodes and carry phrase history across boundaries

User explicitly requested fixing the PP-29f1d38f6915630618bac75b repetition gap.
Extended opening_out episodes now retain their own transformed idea but vary its
continuation after two statements. Groups earn local-harmony arrivals and space.
Development no longer starts with a third literal source statement immediately
after two refrains. Preserve A returns, section lengths, meter and track duration.

In the archived 72-bar case, B's repeated rhythm run falls from 14 to 2; distinct
B rhythms rise from 1 to 5; whole-track identical melody runs fall from 5 to 2.
Duration remains 105.502552s. Full 160 tests pass, 324-piece identity audit passes,
864-case matrix has no new regressions, and four full Noire renders pass.
Evidence and listening links: docs/FEEDBACK_PP-29f1d38f6915630618bac75b.md.
This supersedes the earlier note that its phrase/form issue remained unfixed.

Completion: production build/install succeeds; installed modules match workspace,
corrected rendered score matches current generator, and Noire state is unchanged.

## 2026-09-10 — Reassess novelty against continuity using complementary feedback

PP-3b68984f34aafcdb75709209 is reported as insufficiently repetitive at Coherence
1.0. Exact archived score shows simultaneous melodic, harmonic and register
changes, plus a canonical-head / section-tail octave mismatch. Its larger form
uses six-/ten-bar groups and a nineteen-bar build, although most phrases are
two bars. The user prefers a familiar melody when bass changes, and small melodic
variation when bass is stable. This supersedes treating low melodic duplication
or a blanket two-repeat limit as sufficient evidence of improvement.

Next design: coordinated change in regular four-/eight-bar groups, smaller
phrase-family variations and consistent register within a phrase. Preserve both
this continuity case and the earlier excessive-loop case as complementary
regressions. No code retuning in this diagnostic turn. Details:
docs/FEEDBACK_PP-3b68984f34aafcdb75709209.md.

## 2026-09-10 — Implement coordinated variation and regular grouping

User approved all three changes and required verification across generated tracks.
Implemented shared four-bar layer coordination, whole-phrase variants with one
small tail edit, and regular larger body groups with explicit compact-form/coda
exceptions. Development and partial-answer tails now share the realized head's
register. This supersedes the blanket two-repeat rule and independent per-unit
melodic novelty from the previous repetition fixes. Harmonic and semitone guards
remain active. Luna agents implemented grouping and independent checks; root
integrated the scheduling/phrase changes and verified rendered output.

Verification complete: 169 tests pass; 864-case matrix has zero new regressions
(three recorded pre-existing sparse Reverie colour omissions); 324-piece theme
audit and 108-piece coordinated audit pass; 216 sustain-aware voicing cases have
zero optional-support semitone clashes. Twenty-two full owned Kontakt Noire
renders pass audio checks, including both archived originals, both corrected
tracks, and every character/form combination. Noire state unchanged. All twenty
new rendered scores match the final generator. Production build/install done;
all 24 bundled modules match workspace. An open app needs restart to load them.

Report, exact comparison windows and limits: docs/COORDINATED_VARIATION.md.
Audio remains local; no archive rewritten and no generated audio committed.

## 2026-09-10 — Show the performed piece's structure in the player

Added a responsive section list below playback controls, independent of keyboard
visibility. Each item shows its name, bar range and performed start time. The
current section follows playback, pause and seeking; clicking a section uses the
existing seek command. Structure comes from contiguous blueprint-section spans
in the exact playing score, preserving separate refrain returns and ground cycles.
It refreshes at each piece/replay and never uses the next-piece settings to infer
the current form. No composition/audio changes.

Validated score-clock coverage for all three forms and meters, legacy/empty
scores, and desktop lifecycle tests (27 passing). Built the Swift app and checked
rendered wide and narrow layouts using a local preview harness without starting
the audio engine. Installed build; an already-open app requires restart.

## 2026-09-10 — Move structure into an optional left pane

At widths of 1120 points and above, structure occupies an independently scrollable
250-point left pane, leaving playback/keyboard centered and settings on the right.
Narrower windows retain the inline structure layout. A toolbar sidebar button
shows/hides structure in both layouts, persisted with AppStorage (`showStructure`).
An empty pane explains that sections appear after starting a piece. Current-section
highlighting and section seeking remain unchanged.

Built and installed successfully. Visually checked an 80-bar ground fixture in
wide shown/hidden states and the narrow fallback using the local SwiftUI preview
harness. No engine or composition changes; no audio rerender needed for this
layout-only change.

## 2026-09-10 — Expose section roles and score details

Ground cards now say Opening idea or Development rather than generic Variation.
Every card includes its internal role/blueprint-section ID plus recorded motif
operation, development axis, phrase variant IDs, chord sequence and register
offset when available. Motif labels prefer the realized theme_operation over
the earlier planned motif_operation. Variant IDs remain raw because archived
engines used different variant families. Chord cycles are compressed only when
the complete sequence repeats exactly. Sidebar widened to 280 points for details.

Validated 28 section/desktop tests, built and installed, and inspected the wide
SwiftUI ground-form preview. Composition and audio generation remain unchanged.

## 2026-09-10 — Diagnose PP85 episode harmonic pacing

Exact archived PP-85fb450839cf93b4d707931e confirms B's six-chord progression
is stretched across 36 bars (4/7/7/7/7/4), while C repeats two near-identical
Dorian cycles. B's shifted chord boundaries also keep every melodic variant at
zero under the recent coordination policy. Proposed next change: phrase-based,
mode-aware harmonic planning with explicit arrivals, followed by coordinated
melody and real Noire listening comparisons. Diagnosis and acceptance plan in
docs/FEEDBACK_PP-85fb450839cf93b4d707931e.md. Proposal only; engine unchanged.

## 2026-09-10 — Implement a single harmonic-plan owner

Selected a phrase-role graph with mode-native phrase families inside a deep
harmonic planner, rather than a chord random walk. Added frozen plans and phrases,
coverage/cadence/ground/role validation, and generated per-bar provenance.
Removed downstream recall, development and modal chord overwrites from composition.
B/C use related, distinct phrase families; mobile duration grows through complete
phrases rather than stretched chords. Exact PP85 regression now exercises the
public compose seam. ADR: docs/adr/0001-harmonic-plan-ownership.md.

Integration caught an empty optional-support candidate set; optional support now
yields when no safe note fits. Foreground balancing now bounds each support voice
so later removal of a quiet voice cannot expose a bass louder than the melody.
Verification in progress: full tests, 864-case structure/tonality matrix, 216
independent familiarity/voicing scores and owned-Noire comparisons. Generated
scores/audio stay private in renders/harmonic-planner.

Verification complete: 176 tests pass; 864 score cases have no new regressions
(three previously recorded sparse 16-bar Reverie/major/ground colour failures
remain). An additional 216 scores pass independent emitted-note familiarity,
sustain-aware voicing and mobile chord-run checks. Eighteen full owned-Kontakt
Noire renders pass audio checks: three archived before/after pairs plus 12 fresh
examples covering all six characters, four modes and three forms. All 15 revised
renders have zero audited support semitone clashes and no familiarity failures.
The saved Noire state hash is unchanged. These are objective checks, not a claim
of listener preference.

Built and installed. All 25 installed Python modules match the workspace; the
installed engine reproduces all 15 revised rendered scores exactly from their
original requests. Fresh matrix requests used automatic tonic; archived
comparisons used explicit archived tonic. Restart an already-open app to load
new generation code. Archived replays retain their original score.

Evidence: docs/audit/harmonic-planner-{matrix,scores,audio,install}.json.
PP85 B's longest chord hold changes from seven bars to two; C now develops four
four-bar cycles rather than two. Full matched B and C excerpts are in
renders/harmonic-planner/85-{before,after}-{opening_out,development}.wav.
No generated audio or instrument state is committed. No commit was made.

## 2026-09-10 — Research phrase function after PP358 repetition feedback

User finds the new-planner PP358 episode B repetitive over its 40 bars/~71s.
Open Music Theory research supports revisiting form allocation and audible
continuation, not adding more chord tuples alone. Current role labels do not
change harmonic rhythm; the graph restarts departure to fill residual episode
bars. Keep single ownership, but investigate bounded complete episode arcs,
explicit extensions, and realized developmental mechanisms. Proposed controlled
listening experiments and cited sources: docs/OMT_EPISODE_RESEARCH.md.
No new engine change in this research task. Earlier structural passes should
not be interpreted as evidence of listener preference or earned duration.

## 2026-09-10 — Proceed with finite refrain episode arcs

Implemented planner version 2 after user authorized proceeding from OMT research.
An immutable EpisodeArc is shared between form allocation and harmonic planning.
Refrain episodes are bounded to 24 bars and end rather than cycling back to their
opening. Additional requested duration adds A/episode alternations; exact total
bar count and a short coda remain. Presentation uses two-bar harmonic spans,
continuation one-bar spans. Existing arch and ground policies are retained.
Each C/E/etc. development passage resets its local variation schedule. Native
structure titles support D/E and later episodes; audits inspect all A returns.

PP358 now has 20-bar B (~35.7s), 20-bar C (~36.5s), and 16-bar D/E episodes with
A returns between them, still totaling 96 bars. Its archived B lasted ~71.2s.
The user-owned archived score remains unchanged. A private version-1 planner
snapshot supports a shorter-form-only comparison alongside the final combined
form/harmonic-rhythm revision. Listening artifacts: renders/episode-arcs.

179-test full suite passed, followed by five focused arc tests including three
additional coverage/state-reset tests. 864-case matrix has no new regressions;
216 independent familiarity, voicing and chord-run checks pass. The three known
sparse Reverie/major/ground colour failures remain. Real Noire comparisons and
installation verification are in progress; subjective preference is not inferred
from the structural passes.

Completed: 21 full Noire renders pass audio checks, including PP358 archive,
shorter-form-only control and combined revision, prior PP85/PP29/PP3b comparisons,
and 12 fresh character/mode/form cases. All revised/control scores pass the
independent familiarity and support-clash checks. Saved Noire state is unchanged.
Built and installed successfully: all 26 installed modules match, and all 16
final revised rendered scores reproduce exactly in the installed engine. The
form-only experimental control deliberately uses the private version-1 planner
and is excluded from installed version-2 score parity. Evidence files are
`docs/audit/episode-arcs-{matrix,scores,audio,install}.json`.

PP358 listening excerpts include the entire first B/C episode and following A,
so its return is audible. Final example: renders/episode-arcs/358-after.wav;
B plus A: renders/episode-arcs/358-after-opening_out.wav. Restart an already-open
app to load the installed code for new generations. Archived scores are unchanged.
No commit was made. Render success and structural evidence do not establish
subjective preference; the full episode comparisons are available for listening.

### 2026-09-10 — PPbe89 Answer/Retreat plateau, planner v3

Exact archived evidence preserved privately at renders/role-contracts/be89-before.json.
The user reports both passages sound excessively repetitive. Seed 2044138302,
Driving/Dorian/12-8, developmental arch/echo, 96 bars: Answer 12 tonic bars followed
by Retreat 12 tonic bars. The two-bar theme endpoint overwrite explains Answer;
static Retreat plus unconstrained arch growth explains the adjoining plateau.

Implemented role capacities in form.py and complete post-constraint harmonic
validation. Tonic melody no longer requires tonic harmony at every phrase end.
The revised Answer is eight bars (i–IV–i–i | IV–IV–i–i); Retreat is four bars
(IV–IV–i–i). Exact total length remains 96. Arch development uses a finite
extension/arrival path rather than restarting departure to fill its capacity.
See ADR 0001 amendment for supported lengths and ownership.

Verification so far: full 184-test suite passes plus four additional role contract
tests (six role tests total); all lengths 16–99 allocate across all characters and
arrangements. 864 matrix cases have no new regressions, and 216 independent scores
pass familiarity, voicing and mobile harmony checks. Three pre-existing sparse
Reverie/major/ground colour audit failures remain. Owned-Noire rendering and
installed-engine verification are in progress. Do not infer listening preference
from these objective checks.

Completed v3 verification: 20 full owned-Noire renders passed audio checks;
all 16 revised scores passed familiarity and support-clash checks. Installed
successfully; all 27 engine modules match source hashes and all 16 revised
rendered scores reproduce exactly in the installed interpreter. Evidence:
`docs/audit/role-contracts-{matrix,scores,audio,install}.json`. Full 184-test
suite plus five subsequently added regression tests passed (seven role contract
tests total). Working diff whitespace check passes. No commit made.

Exact revised durations: Answer 8 bars / 14.9 seconds (previously 12 / 22.1),
Retreat 4 / 7.7 (previously 12 / 22.4), development 35 / 63.1 (previously 27 / 48.9).
The complete piece remains 96 bars / 176.5 seconds. Longer development is a
material listening tradeoff of retaining exact total length, despite its finite
harmonic trajectory. Full original/revised recordings and entire Answer, Retreat
and development excerpts are at `renders/role-contracts/be89-{before,after}*.wav`.
Restart an already-open app for new generations. Archived scores are unchanged.

### 2026-09-10 — PP0102: Auto must offer harmonic development

Exact archive/settings establish Auto selected Ground for the reported identical
Developments 2–7. All 23 body cycles repeat i–ii–VII–IV; melodic variants advance
but harmony is intentionally invariant. The earlier fixes excluded this deliberate
Ground contract. Changed Auto eligibility to arch/refrain, retaining explicit
Ground. UI labels Ground statement/variation and describes Auto's candidates.
See docs/FEEDBACK_PP-0102ea2b49a52965ac6e934a.md. 17 blueprint/journey tests pass.

Completed PP0102: both full Noire recordings pass audio, support-clash and theme
checks (`docs/audit/auto-form-audio.json`). Built and installed successfully;
all installed Python modules match the workspace, and the revised Auto score
reproduces exactly in the installed interpreter. Restart the app for new Auto
selections. Archived Ground playback remains unchanged. No commit made.

### 2026-09-10 — audible retreat and supported climax

User reports bass-only retreats and unpleasant climaxes across recent arches.
Reviewed four newest exact archives plus the latest positively rated archive;
all five share bass-only four-bar Retreat and a VII climax with 12 support
attacks at Texture 1 in compound meter. See docs/ARCH_RETREAT_AND_CLIMAX.md.

Retreat now keeps a quiet thematic echo. Climax resolves through the harmonic
planner to a sustained tonic near the preceding melody, removes its extra
appoggiatura, and preserves sparse support through Texture and meter conversion.
Keep these improved roles in Arch; use the already-supported Refrain/Auto paths
for pieces without mandatory retreat/climax. No speculative form redistribution.

New failing-before/passing-after score regressions cover all characters/meters
and Texture extrema. 864-case matrix has no new regressions (three previously
known Ground colour failures remain). 16 full owned-Noire renders pass, all 11
revised scores pass support-clash/familiarity checks, saved instrument state is
unchanged, and all five revised archives reproduce exactly from final source.
Audio checks do not establish subjective preference. Full suite and installed
app verification are being completed. No commit made.

Completed: full 194-test suite passes and working diff whitespace checks pass.
Built and installed; all 27 installed Python modules match source and all 11
revised rendered scores reproduce exactly in the installed interpreter
(`docs/audit/arch-roles-install.json`). Restart the open app for newly generated
pieces; exact archived playback remains unchanged. No commit made.


## 2026-09-10 — Compensate visual keyboard for output latency
- Key events were emitted before rendering and animated immediately, ahead of buffered audio.
- Emit after rendering/route selection; carry the opened stream's reported output latency to the native keyboard scheduler. Core Audio transport provides fallback minimums of 200 ms for Bluetooth/LE and 2 s for AirPlay; use the larger value, not their sum. Wired outputs use reported latency. MIDI-only retains zero device delay.
- Recalculate on route open/resume/switch. Invalidate pending keyboard changes when delay changes; existing pause/stop/seek generation guards remain in place. This changes keyboard animation only, not audio or transport position.
- Verified 31 desktop/playback tests, including latency propagation and wireless fallback behavior, plus Swift typecheck. Live Zen Zone Bluetooth route reported 0.938 s (used directly). Wireless estimates remain approximate and require listening on each target device for subjective alignment.
- Built the installed macOS app successfully. Real Kontakt 8 / NOIRE Felt probe rendered 20 s of finite audio (peak 0.146, RMS 0.0175); plugin logged preset-slot warnings but rendering succeeded. Acoustic end-to-end wireless synchronization was not measured. Restart the running app to load the rebuild.

## 2026-09-10 — Prismatic Aurora alternate visualizer
- Added a native SwiftUI Canvas aurora: woven spectrum surface, pitch-local deformation, glowing held-note nodes, attack rings, rising filaments and fading sparks. It depicts MIDI note activity, not an audio waveform or measured loudness. Uses the existing output-latency-compensated scheduler, including repeated attacks; pause/seek/stop clear the history with the existing generation guard.
- Keyboard/Aurora segmented selector persists in UserDefaults; Aurora is the initial default. Existing visualizer visibility preference remains supported. Added immersive dark presentation with play/pause and Escape/Back to player. No changes to synthesis or instrument state.
- Animation is capped at 30 fps and stops when not playing; Reduce Motion retains static pitch-responsive illumination. Attack storage is bounded to 128 events, with rendering limited to 64 recent attacks and a four-second lifetime.
- Verified Swift typecheck, optimized installed app build, 31 desktop/playback tests, and diff whitespace. Native UI checks covered live Keyboard/Aurora switching, preference persistence after restart, immersive entry/exit, pause and cleared notes. Visually inspected normal and full-screen live rendering. Real owned Kontakt playback reached first_audio on Zen Zone with 0.949 s output-delay compensation; live health reported 0.0064 s max processing per 0.0464 s audio block on the first validation run. Acoustic Bluetooth alignment and subjective visual preference remain listening/viewing judgments.
- Built and opened /Applications/Piano Player.app; left paused with Aurora selected. No commit made.

## 2026-09-10 — Fix Aurora UI performance regression
- Cause: active keys and attack history were published on Player, invalidating the entire native player view (transport, structure and settings) repeatedly for each MIDI event. A three-second live sample showed substantial main-thread SwiftUI graph work. Move note state into PerformanceVisualState, observed only by the visualizer panel/immersive view; preserve output-delay scheduling and clear/generation behavior.
- Reduce renderer cost without removing the art: compute pitch/ripple influence once per horizontal sample instead of once per strand, use asynchronous Canvas presentation, and composite all bloom paths in one filtered transparency layer instead of individual blur passes.
- Added scripts/visualizer_perf.py, a silent native UI regression harness that replays dense PLAYER_KEYS through the actual Player receive/scheduler and PlayerView. It does not initialize an instrument. The original source fails: 1,464 note-driven root invalidations and 23.15 ms main-loop p95. Fixed source passes: zero root invalidations, 13.06 ms p95, 20.05% CPU versus 26.31% on that original-source replay. Initial exploratory original run reached 37.10% CPU / 28.53 ms p95. Timings vary with system load; deterministic isolation is the important regression assertion.
- Keyboard control also showed an 83 ms maximum startup gap. Use a 100 ms worst-gap budget plus a 20 ms p95 budget, rather than attributing all startup work to Aurora; fixed max was 91.57 ms with zero >100 ms stalls. See docs/audit/visualizer-performance.json. The harness is a UI responsiveness probe, not an acoustic-latency or delivered-frame-rate measurement.
- Optimized installed app builds, 31 desktop/playback tests pass, and diff whitespace checks pass. Confirmed real Kontakt playback, visibly active Aurora, and responsive warm Resume/Pause in the installed app. Engine health: 9.66 ms max processing per 46.44 ms audio block. Cold Kontakt preparation still took about 32 seconds after restart; this change addresses UI/visualizer contention, not sample-library loading. Left app paused with Aurora selected. No commit made.

## 2026-09-10 — Replace Aurora Canvas with display-paced Metal
- The previous performance fix measured UI timers, not frame delivery, and missed the reported animation failure. New renderer-callback instrumentation reproduced only 10.3 Canvas draws/sec (p95 gap 133.7 ms) during the dense-note replay despite healthy UI timers. The Canvas was under a 30 FPS TimelineView whose date never entered the drawing inputs; it was not a reliable animation clock. Its explicit pause flag also froze the art, contrary to the user's desired ambient movement.
- Researched Apple's MTKView render loop, frame pacing, presentedTime callbacks and CPU/GPU synchronization. Replaced the dynamic Canvas with native MetalKit in macos/AuroraRenderer.swift. GPU vertex/fragment shaders generate luminous ribbons, plumes, rings and particles; no repeated SwiftUI Path tessellation or offscreen blur passes. Small copied parameter arrays, cached pipelines, one command buffer/render pass, nonblocking three-frame in-flight bound. The render clock runs independently of music state and prefers the display rate up to 120 Hz. No third-party library or instrument change.
- Hold strengths ease toward note state; attack trails dissipate while paused, and the underlying field continues to flow in idle/paused/playing states. Respect Reduce Motion and stop drawing occluded/detached views. Retain keyboard selection and note-state isolation. Updated the installer to build both Swift source files.
- Upgraded scripts/visualizer_perf.py to assert delivered animation as well as responsiveness. On this 60 Hz display: playing 59.13 presented FPS, paused 58.81, immersive 59.87. All p95 presented intervals 16.67 ms; average GPU work 0.61 / 0.29 / 0.93 ms respectively. Some isolated missed refreshes remain (1 / 6 / 1 gaps >25 ms in these eight-second runs), so this is measured near-60 FPS, not a zero-dropped-frame claim. Original Canvas fails the new frame budget; all three Metal scenarios pass. See docs/audit/aurora-metal-frames.json.
- Swift typecheck, optimized app build, 31 desktop/playback tests and diff whitespace checks pass. Completed native inspection of the installed Metal build in normal and immersive layouts, live note reactions, and continuously changing paused geometry. Owned Kontakt live health reports 6.48 ms max processing per 46.44 ms audio block. Left the installed app paused in immersive Aurora, still animating. No commit made.

## 2026-09-10 — Edge-to-edge immersive playback and v0.1.4
- Immersive Aurora now enters native full screen, hides the window toolbar, removes card framing, padding and decorative labels, and extends the ribbons to the screen edges. Escape/Back restores the player and its previous full-screen state.
- Following the user's updated preference, keep a lightweight playback dock always visible over the art. It provides previous/next, ±10 seconds, Play/Pause, elapsed/total time and a scrubber. Scrubbing seeks once on release rather than repeatedly restarting audio during a drag. Space remains available.
- Release v0.1.4 includes the alternate keyboard/Aurora view, Metal rendering and note-isolation improvements, frame-delivery probe and audit results, and immersive playback. Bundle metadata reads the version from pyproject.toml. Native builds explicitly target macOS 13, include the Metal renderer, and rebuild when the build recipe changes. The GitHub release workflow uses checked-in release notes when present.
- Full Python suite: 196 passing tests. Native release-candidate build succeeds with bundle version 0.1.4 and Mach-O minimum OS 13.0. Final edge-to-edge/dock replay passes at 60.00 presented FPS, 16.67 ms p95 intervals, zero >25 ms gaps, and 1.26 ms mean GPU time. Verified native automatic full-screen entry, persistent dock and timeline visibility, live Kontakt Play/Pause, exact +10-second seek while paused, and Escape restoring the normal window/toolbar. Release is ready for tagging.

## 2026-09-12 — Coordinated melodic vocabulary (in progress)

User clarified that perceptible right-hand vocabulary is the priority, then
requested both-hand expansion and explicit harmonic-planner-like architecture.
Added an immutable phrase arrangement plan, shared gesture catalogue and
deterministic foreground realization. Hand coordination now acts on complete
accompaniment attack groups before emission. Harmony and thematic anchors keep
their ownership. Research and extension rules: MELODIC_VOCABULARY.md and ADR 0002.
Implementation is frozen and verified: eight new tests pass; a 144-piece mixed
style/meter/mode/form/Texture audit exercises all nine recipes with zero safety,
support-clash or foreground-sustain failures. Eight full matched Noire recordings
pass audio gates. Each pair preserves exact structural melody and harmony.
Final review added shared effective-recall ownership and full-LH fallback when
right-hand figuration cannot emit. A release margin prevents foreground notes
from catching a semitone on repedal across bar boundaries. The concurrent climax
integration exposed two short-refrain failures: planned repedals were not yet
available to foreground feasibility. Resolve them centrally before either hand;
both exact cases and the full blueprint matrix now pass without weakening the
recall audit. Eight vocabulary tests and the 144-piece matrix pass again.
The concurrent climax
task's crest_window changes are preserved and it owns the final combined test,
build and install. No commit, instrument-state change or concurrent install here.

## 2026-09-11 — Research-led phrase and accompaniment variety (in progress)

User requests substantially more distinct phrase-level arp/chord patterns rather
than recurrent melody/wait/melody, using proven musical vocabulary. Researched
Pianote, teoria, Hal Leonard/Wiley, Creative Piano Teacher, Open Music Theory;
visually studied pages 1 and 3 of Tony Anderson's official Butterflies score
already stored privately. Detailed source-to-decision map: docs/PHRASE_VARIETY.md.

Implemented 20 additional accompaniment templates in six families, a seeded
piece palette with context/recall/variation scheduling, ordered voicings, native
meter realization after the legacy remapper, and six source melodic shapes.
The default composer uses the expansion automatically. Protected arch arrivals
and the immutable harmonic plan retain ownership. Reverie's dedicated melodic
source remains; accompaniment broadens. No reference tune is imported.

Initial six complete before/after Noire renders pass audio checks. Regression
checks found and corrected refrain voicing reset and ineffective upper Texture;
new melodic long notes also needed contraction before the deliberately longer
Answer arrival. Final full suite, emitted-diversity audit, broader plugin renders,
and installed-app verification remain. Baselines and checkpoint audio are under
renders/phrase-variety. No commit or instrument-state change made.

Completed phrase variety: 203 tests pass. The 864-case matrix has zero new
regressions; the same three pre-existing sparse Reverie/major/Ground colour
failures remain. A separate 360-piece emitted-note audit passes safety,
blueprint, familiarity and independent sustain-clash checks; every new template
is used. Each character exercised 6–8 home templates across its sampled meters;
the five general characters exercised all six phrase shapes. Median largest
opening attack gap in 18 matched pairs changed from 2 to 1.125 quarter-note
beats (mixed meters); some intentionally held/chordal examples have longer
attack gaps. These are attack measurements, not acoustic silence or preference.

Final 103 complete owned-Noire renders pass (60 mixed cases, 18 before/after
pairs, plus archived current-listening comparison and five fresh seeds at the
user's actual controls). All have zero independent support clashes and zero
familiarity failures. Every new template appears in the final rendered material.
Saved repository instrument-state hash is unchanged. Interim audio is retained
only as a checkpoint; final evidence is phrase-pattern-{audio,current-audio}.json.

Built and installed /Applications/Piano Player.app version 0.1.5. All 28 bundled
engine modules match source, and all 84 final revised rendered scores reproduce
exactly in the installed interpreter. Real native playback generated PP1576b245
with a continuous-line theme, Alberti home figure, triad-arch moving figure and
rolled-chord release; 319 emitted new accompaniment notes. Current and next
composition took 42/67 ms. Live instrument processing peaked at 14 ms per 46 ms
block in the recorded probe. Paused the app at the new piece's beginning and
restored the original volume. Settings and archived performances are preserved.
No commit or release upload made. Subjective preference remains for listening.

### 2026-09-12 — climax research: intensity versus closure

User reports revised climax sounds like the song ends, then restarts. Research
only this turn; no generator changes or installation. The prior tonic/held-note
revision combined closure cues too strongly. Current code still fixes apex to
one bar, replaces its foreground with one sustained tonic, then enters release.

Recommended next design: remove mandatory standalone apex behavior, retaining
an optional phrase-spanning intensity crest. Continue thematic motion through
it; plan approach, peak and continuation together. Distinguish peak intensity
from cadential finality. Dynamics, voicing and contextual rubato can emphasize
existing musical direction; timing alone cannot reliably repair an ending-like
phrase. Allow restrained pieces to use modest local waves without a dramatic
summit. Do not simply lengthen the held tonic or restore dense/dissonant peaks.
An initial 4–8-bar phrase-spanning comparison with a brief high point is a proposed
app experiment, not a universal theory rule. Compare full approach/continuation
and endings, with false-ending listening feedback as the key acceptance signal.

Sources consulted: Alan Belkin, Practical Guide to Musical Composition (French
edition), pp.29–32 and 41–45:
https://alanbelkinmusic.com/wp-content/uploads/2024/09/PDF-Forme.pdf
Cadential conclusiveness:
https://musictheory.pugetsound.edu/mt21c/PeriodForm.html
Farbood & Upham (2013), empirical tension/performance study; local rubato's
independent contribution remains uncertain:
https://www.frontiersin.org/journals/psychology/articles/10.3389/fpsyg.2013.00998/full

### 2026-09-12 — implement continuous phrase crest

Removed the separate apex role, retained exact requested duration, and moved its
bar into complete development phrases (capacity36). Harmonic planner v4 keeps
mode-native motion through the final development phrase without an interior
forced tonic stop. New crest.py spans final4 development + first4 release bars
(or shorter compact spans), retaining melodic register and related continuation.
Spacious/Reverie/compact pieces use gentle waves. Pattern and gesture selection
carry across the seam; expression omits the old section-ending slowdown there.
The true final cadence remains explicit. See docs/PHRASE_CREST.md.

New failing-before/passing-after continuity tests cover the full form length
range and 72 character/meter/mode combinations. A 216-case emitted-score matrix
passes safety, form, familiarity and support-clash gates. Final combined suite:
214 tests passed. Completed 18 owned-Noire recordings (nine before/after pairs),
plus the concurrent vocabulary task’s eight recordings. All audio gates passed;
render source hashes match the settled engine. Archived scores and instrument
state are preserved. Built and installed /Applications/Piano Player.app. All 31
engine modules match source; all 13 revised rendered scores reproduce exactly
in the installed interpreter. See docs/audit/phrase-crest-install.json. Restart
the app to load the combined changes. No commit or release upload made. Listener
preference remains to be assessed with the saved full-context comparisons.

### 2026-09-12 — research recent harmonic similarity

Analyzed latest 25 usable saved scores: 21 use 1–1–4–5/7 openings,
three use 1–1–4–4; 21 repeat the first four bars verbatim in bars 5–8.
All opening basses follow roots. Question harmony is fixed independently of
seed; whole-score uniqueness hides the opening bottleneck. Recommend authored
opening behaviors with varied bass trajectories, harmonic durations and arrival
timing, plus cross-piece opening memory; retain within-piece repetition.
Research and evidence: docs/HARMONIC_VARIETY_RESEARCH.md and
 docs/audit/recent-harmony-history.json. Analysis only; no engine changes,
installation or new audio. Composer interviews support repetition and timbre as
expressive resources, not a universal progression recipe. Future changes need
owned-Noire sequential-opening and whole-piece listening comparisons.

### 2026-09-12 — architecture review for connected whole-piece variety

User emphasizes variety throughout each score and a meaningful relationship
between opening and later passages. Review recommends deepening harmonic
planning with explicit actual-theme support, planned bass behavior and related
phrase transformations. Preserve ADR 0001 sole harmonic ownership and ADR 0002
arrangement ownership. Existing canonical-pitch recall is valuable; independent
opening recipe expansion would fight implicit tonic-theme assumptions.
Later-section audit of 24 recent arch scores finds identical eight-bar answers
in all six major examples, identical retreats in all nine Mixolydian examples,
and 20 distinct mode/sequence development passages. These are score observations,
not subjective listening results. Session currently remembers key/mode rather
than harmonic behavior. First implementation should carry a contrasting behavior
through opening, answer, development, return and ending, then expand vocabulary
and session memory. No engine edits in this review; exact interfaces undecided.

User refinement: whole-piece harmonic behavior must express the resolved mode.
Keep mode-native vocabulary and characteristic melodic tones/cadences, rather
than mechanically mapping one degree recipe across every scale. Dorian natural
6 and major IV, and Mixolydian flat 7 with major tonic, are useful colors, not
mandatory loops. Preserve a perceptible tonal center through development and
return; minor must distinguish natural-minor color from raised-leading-tone
cadential behavior. Existing per-mode tables are a starting point. Evaluate
variety within each mode as well as across modes. Reference: Open Music Theory,
https://viva.pressbooks.pub/openmusictheory/chapter/modal-schemas/ and
https://viva.pressbooks.pub/openmusictheory/chapter/diatonic-modes/ .

### 2026-09-12 — implement connected mode-native harmonic behaviors

Planned in docs/HARMONIC_BEHAVIOR_PLAN.md and implemented with three Luna
subagents plus parent integration/review. Planner version 5 chooses question,
rocking, descending or hovering once per score, with explicit per-mode material
and related stable/mobile roles. Actual theme-head support and chord-member
bass intent are resolved in harmony; form no longer selects inversions.
Refrain A restores its complete source harmony and sounded melody; arch return
still settles to tonic. Ground remains invariant with a register-consistent
final foreground. Arrangement and performance retain their existing ownership.

Session history now tracks behavior across keys, modes and desktop Next stream
resets. Only actually played scores count; old archives remain replayable.
Handover harmony uses actual boundary chord members. A tempo-dependent
accompaniment occupancy filter exposed by the new bass vocabulary was repaired.
Specific old root-count/tonic-start assertions were replaced by behavior-aware
movement and source-return requirements; corrupted returns still fail.

Final verification: 235 tests pass; 172 emitted-score cases pass with zero
support-clash/familiarity failures. Fixed settings show four distinct openings
per mode and four answer/retreat/development/release/return fingerprints;
Dorian opening-out has three. Completed 32 full owned-Noire recordings (eight
before/after pairs plus sixteen forced behavior-by-mode scores), all audio gates
pass. Source provenance and instrument-state hash verified. Sixteen eight-bar
opening excerpts and full comparisons are in renders/harmonic-variety/listening.html.

Built/installed /Applications/Piano Player.app 0.1.6. All 32 engine modules match
source and all 24 revised full rendered scores reproduce exactly in the bundled
interpreter. Restart the app to load the revision. Evidence:
docs/audit/harmonic-variety{,-audio,-install,-verification}.json.
No commit or release upload. No user archive/audio or instrument-state changes.
Perceptual preference remains for listening; automated checks do not prove it.

### 2026-09-12 — deepen the score-generation pipeline

Implemented the architecture review with Luna subagents in dependency order.
The public `compose` interface is now a small facade over private planning,
phrase-intent and concrete-realization modules. Frozen composition and phrase
plans prevent later phases from rewriting form, harmony or arrangement intent;
the legacy JSON score remains the external format. A shared role-policy module
owns stable section semantics and the finite phrase-role graph without moving
chord ownership out of harmony or hand coordination out of arrangement.

One score-clock module now supplies beat/second conversion to realization,
meter, expression, patterns, melodic vocabulary and MIDI export. Typed score
values provide validated migration seams for notes, pedals, units and tempo.
Private finalization owns same-key, optional-support and physical-span policies;
compatibility aliases remain for existing callers and characterization tests.
No graph database, dependency-injection framework or class-per-helper design was
introduced. Four representative complete-score JSON hashes remained unchanged
through every extraction. ADR 0003 records the ownership and extension rules.

### 2026-09-22 — musical extensions as vertical slices

Implemented the six-item Astra handoff, keeping musical ownership in focused
modules. Lydian extends scale/labels, authored harmonic behaviors, journey,
CLI, native Mood and tonal auditing. 6/8 extends remapping, native accompaniment,
expression's dotted pulse, native Meter and MIDI checks. Expression now applies
a bounded push/relax gesture in the final clock, preserving cadence depth.

Two-/four-bar ostinati retain contour across melodic phrases and adapt through
the existing chord voicer. Their phase restarts with a formal returning section;
a global phase failed short refrain recurrence and was rejected. Sparse delayed
counter-melody entry belongs to immutable arrangement planning; its realizer
owns register, contour adaptation, rests and feasibility. It replaces another
right-hand decoration and earns a thinner left hand only when it actually emits.

`repetition.py` owns contextual choices, `ideas.py` owns relative transformation,
and the pipeline coordinates familiar/changing layers. The previous fixed axis
rotation is replaced by role-weighted choices. Exact, subtle, developed and
transformed tails retain heads and arrivals; complete all-copy mobile passages
spend their remaining familiarity budget on one eligible variation. Required
returns and ground harmony retain their contracts. These are compositional
choices, not claims of a universal sentence-form rule.

App testing exposed a Lydian support/motion conflict. Harmony now resolves both
constraints together before freezing the plan: it searches supported head chords
while preserving the behavior's motion requirement. The shared motion predicate
also validates the final plan. 1,536 Lydian plans across lengths, characters,
forms and all four behaviors pass. A first-match chord replacement did not
preserve motion and was removed. No renderer or melody-stage harmony patch was
introduced.

Research, module boundaries, user controls and listening caveats are documented
in docs/MUSICAL_EXTENSIONS.md. Generated audio, plugin state and libraries stay
local. Automated measures establish stability and audible changes, not listener
preference or a guarantee of artistic improvement.

Final verification: 270 regression tests pass; 216 emitted-score cases and
1,536 Lydian harmonic plans pass. Fourteen feature recordings plus sixty style
recordings pass the owned-Noire audio gates; five pre-change recordings provide
matched comparisons. Recorded 6/8 figures accent both compound pulses, with the
second weaker than the downbeat. The install's 41 engine modules match source;
its bundled interpreter reproduces all 74 performances (14 complete score
objects; 60 style cases' notes, pedals, clocks, bars and performance metadata).

Native app test selected Lydian and 6/8, played PP-e51613d53b2a88f73e20014c through
its arch and automatically continued into PP-ebacc709f6be3337cd1e501b (refrain).
The engine recorded successful live audio and processing within its block
budget. Paused, restored Dorian/Auto meter/original volume, and closed the test
session before the final install. No ratings or listener preference were
invented. Source, audio, comparison and installation evidence is under
`docs/audit/musical-extensions-*.json`; listening page:
`renders/astra/listening.html`. No commit or release upload was made.

## 2026-09-22 — Whole-piece varied repetition

User correction: variation must consider the combined left/right idea throughout
all sections. The initial restriction to opening-out/development followed existing
sentence machinery and was too narrow. Research in OMT's sentence chapter and
Salley/Noble (linked in ADR 0004) supports retaining recognizable ideas while
varying parameters in context; it does not require changing every occurrence.

Implemented `repetition_texture.py`, one shared arrangement-realization stage
across all forms/styles/meters/modes. Two-bar cells and short tails carry history
across sections. Compare both hands independently; microtiming and velocity do
not excuse an otherwise literal repeat. On a familiar texture, choose a bounded
weak-attack breath/displacement, or voice-balance change for sparse/protected
material. Keep melodic pitch/onset, bass, harmony and final resolution intact.
Existing melodic-tail development remains in its original owner; no second chord
planner or renderer-specific musical rules were added. Every decision is recorded.

Validation exposed two contract issues: returns must permit bounded support
variation, and similarity/palette checks must see support after its feasibility
guard. The latter now runs before repetition; the final guard still runs after
expression remaps timing. The return audit permits two independently varied weak
attacks plus the pre-existing single safe-exit omission, while retaining pulse
anchors, pitch-class palette and role family; corrupted rhythm tests still fail.

720-case audit spans five modes, six styles, three forms, four meters and 17/48
bars. No new failures; 20 baseline failures remain in seed-41 17-bar Unfolding
arches (crest and continuation checks), reproduced with repetition disabled and
explicitly recorded in the audit. All 720 cover every bar; changes occur in seven
sections in this matrix. A synthetic repeated sparse coda also verifies variation
there; naturally distinct codas are not forced to change.

Twelve full Kontakt 8 / Noire recordings (six matched before/after cases) passed
audio and emitted-score gates. Matching source/instrument-state hashes recorded;
waveform RMS deltas are small (-0.001 to -0.037 dB), so the change is local musical
activity rather than a global volume increase. These checks do not establish
listener preference. New listening page has section timestamps and is linked from
the existing Astra page. Installed app contains all 42 matching source modules;
its embedded interpreter exactly reproduced all six final recorded scores.
The native app was already playing when inspected; no playback/settings actions
were taken. A relaunch is needed to ensure its running engine loads the update.

Final regression: full suite 274 tests passed in 227.072 seconds; the focused
repetition suite passed all five tests (including the subsequently added sparse
coda case) in 7.470 seconds. `git diff --check` is clean. No commits, uploads,
instrument-state edits or generated-audio commits were made.
## 2026-09-22 — Celestial Orbit visualizer
- Added Orbit beside Keyboard and Aurora. The same MetalKit surface and renderer produce concentric moving paths, one glowing body per pitch, and fading attack rings and sparks. Orbit consumes the existing latency-compensated note snapshots and retains Aurora's cached pipelines, one render pass, three-frame nonblocking in-flight bound, display pacing, occlusion pause, and Reduce Motion behavior. The selector preference and immersive playback dock work for both Metal scenes. No instrument or synthesis changes.
- After visual differentiation (dark observatory background, amber center, sparse elliptical paths, orange-to-mint note bodies, and no Aurora star field), silent native replay of Orbit on the 60 Hz display: 58.75 presented FPS, 16.67 ms p95 presentation gap, 1.75 ms average GPU work, 10.96 ms main-loop p95, 75.82 ms maximum main-loop gap, zero root invalidations from notes. Swift typecheck and diff whitespace check pass. Probe data: `.local/orbit-perf.json`. Visual taste and audio synchronization still require direct listening/viewing judgment.

## 2026-09-22 — Prism Space geometric visualizer
- Added a third Metal scene: receding square frames define a perspective room, each pitch occupies a wireframe cube in 3D coordinates, held notes grow brighter and larger, and attacks expand into fading cubes. A slowly changing camera angle keeps the room moving when paused. It uses the same note clock, renderer lifecycle, cached pipelines, single render pass, nonblocking in-flight limit, occlusion pause, Reduce Motion behavior, and immersive controls as Aurora and Orbit. No audio or instrument changes.
- Silent native Prism replay on the 60 Hz display: 59.50 presented FPS, 16.67 ms p95 presentation gap, 0.17 ms mean GPU work, 10.67 ms main-loop p95, 48.97 ms maximum main-loop gap, 0 root invalidations from notes. Probe data: `.local/prism-perf.json`.

## 2026-09-22 — Replace Prism with a depth-tested Kaleidoscope
- The wireframe room did not read as 3D. Reworked the same persisted `prism` mode into a mirrored tunnel made of opaque triangular surfaces. Metal now creates a depth32 texture, uses a depth-writing `.less` state for the tunnel, and lights faces with directional diffuse and specular highlights plus distance fog. Panels twist and narrow toward the vanishing point; note activity brightens matching mirrored sectors. The `prism` preference key remains for compatibility, while the UI says Kaleidoscope.
- Native window capture exposed a wrong triangle index that made large jagged holes; corrected the quad triangulation and inspected the next captured frame. Source guidance: Apple MetalKit `depthStencilPixelFormat` and Metal depth-testing documentation. The normal silent performance probe passed after the depth pipeline change; the image capture run added enough overhead to exceed the 20 ms main-loop p95 by 0.06 ms, so capture timing is not treated as a performance measurement.
- Final normal replay passed at 59.25 FPS, 16.67 ms p95 presentation gap, and 10.98 ms main-loop p95; an earlier run had one isolated 121.63 ms main-loop gap and failed the 100 ms maximum gate. Full-screen replay passed at 60.00 FPS with no >25 ms presentation gaps. Both delivered zero root invalidations from notes. Results: `.local/prism-perf.json` and `.local/prism-immersive-perf.json`.

## 2026-09-22 — PP-87dfcd15cb55815491f8c4a4 repeated melodic endings

User reports that opening phrase endings still sound identical after multiple
repetition changes, and explicitly requires a general solution. Collected the
exact archived score through the listening-feedback skill. Its current repetition
metadata confirms the last policy was active. Reproduced the archived notes
exactly from seed/settings: Reverie, C Mixolydian, 6/8, 56 bars, coherence 1.
The first four phrases have the identical C–B-flat–D–D–D–E melody and rhythm.
Ranked hypotheses: unchanged melodic generator, both-hand comparison masking a
melodic repeat, repeated expressive closure. First two confirmed; timing changes
are unnecessary to reproduce the defect. Earlier tests proved technical safety
and accompaniment differences, not the requested perceptual symptom.

Added independent melodic ending memory before optional voice realization.
Preserve the recognizable head, vary a repeated approach, and allow interior open
phrases another chord-supported destination. Cadential goals and literal recalls
retain explicit contracts. This is shared policy across styles/forms/modes/meters,
not a patch keyed to the reported seed. A final-score regression failed before
implementation and passes with distinct opening tails and varying open landings.
See ADR 0005 for musical research, architecture, feasibility rules and limitations.

720 paired before/after score cases: changes in all six styles; 1,812 altered
approaches and 1,587 open destinations; no new failures. Head and cadential-goal
invariants pass. The same 20 baseline short-Unfolding form failures remain, tracked
separately. Saved user history is unchanged; revised performances are separate.

The crest regression found that an alternate open destination could introduce a
tonic stop in a phrase meant to carry forward. Preserved `crest_window` goals
and excluded newly introduced tonic targets there; the existing three-test crest
suite then passed. Final paired matrix above includes that correction. All 14
full Kontakt/Noire recordings passed audio and score gates. The reported opening
changes from D–D–E four times to D–D–E / D–F–E / D–D–G / D–F–E. No claim that
all four endings are unique: three distinct contours replace four exact copies.
Quick 11-second A/B clips are available on the new listening page.

Installed 43 matching engine modules; the embedded interpreter exactly reproduces
all seven revised recorded scores. App playback/settings and saved history were
not changed. Relaunch the app for new generation to load the installed engine.

A broader regression found an independent Spacious example (seed 9, 32 bars,
coherence 0) where changing an earlier ending accidentally duplicated the next
planned variant, erasing development. Added one-phrase look-ahead to reject
candidates that flatten an existing A -> B contrast into B -> B. This is a general
candidate constraint, with its own final-score regression, not a seed exception.
The reported Reverie example and this independent Spacious case both pass.

Final verified result: all 277 regression tests passed in 227.039 seconds,
including both new final-score regressions, the crest suite and all theme-identity
objectives. Final paired matrix: 720 cases, no new failures, 1,812 varied approaches
and 1,587 open destinations across all six styles. All 14 full Noire renders pass;
all seven revised recorded scores reproduce exactly in the installed 43-module
engine. `git diff --check` is clean. No archived scores, feedback ratings, instrument
state, or app playback/settings were modified; generated audio remains local.

## 2026-09-22 — Right-hand patterns as the main idea

User clarified that an arpeggio, recurring chord voicing, or upper pedal tone
can be the tune itself. The prior gesture layer only inserted notes around an
already composed melody; some characters emitted zero notes when forced to an
arpeggio gesture. The initial accompaniment-only patch has been removed.

`foreground.py` now supplies first-class source themes and phrase events before
concrete realization. A native-meter broken-chord contour becomes the actual
motif; voiced chords have a moving top line and two lower right-hand voices;
upper pedal tones use real finger holds across two bars of changing harmony.
The immutable harmonic plan remains authoritative. Continuations alter the
pattern's later turns, and form/return/cadence planning remains shared. Legacy
melody, ornaments, hybrids and countermelody remain available as Melodic line.
No per-character exclusion or meter-only arpeggio family was added. 3/4 and
6/8 both have six eighths, with quarter versus dotted-quarter accents; 4/4 has
eight and 12/8 twelve. See ADR 0006 for the changed thematic contract.

Native Right-hand idea and CLI `--right-hand` offer Auto, Melodic line,
Arpeggios, Voiced chords and Held top note. Fresh UI/CLI defaults use Auto;
existing API callers without a new preference retain Melodic line. Auto makes
a seeded piece-level choice, available in every character (weights 4:3:2:1).
The native UI reports the selected family during Auto playback. The earlier
experimental `patternFocus` preference migrates to the corrected right-hand
choice without editing archived score files.

Verification: the 432-case score matrix spans six characters, four meters,
three new families, three forms/lengths, five tonal modes and control extremes,
with no meter, collision, span, sustain, cadence or foreground-balance failures.
Tests inspect actual six-note melodic streams at Texture zero, full voiced
chord groups, and finger-held notes over harmonic changes. The full suite had
281 passes and one error in the new pedal test (it counted only attack bars,
missing harmony while the note stayed held); the corrected foreground suite
passes. Swift typechecking passes with one existing onChange deprecation.
Six complete saved-state Kontakt Noire renders pass the audio checks after the
final native-meter accent changes; the examples cover all three arp contours.
Final integration checks pass (63 tests plus 31 subtests); the added contour
coverage and preference migration checks also pass. The app is built and
installed: all 44 bundled modules match, and all six rendered scores reproduce
exactly through the installed engine. The user's existing paused app session
was left in place; reopening loads the new UI and engine. `git diff --check`
passes. No instrument state, archived scores or feedback files were changed.
Audio and MIDI stay in ignored renders/right-hand-ideas; reports are under
docs/audit/foreground-ideas-*.json. Musical preference remains a listening
judgment; the checks establish that these are actual foreground patterns.

## 2026-09-22 — Broader right-hand arpeggio vocabulary

Implemented the user's approved order/register/rhythm/cycle design in the
foreground source. Arpeggios now choose a persistent piece signature from
rising, falling, wave, rolling, anchored, converging/diverging and fixed irregular
families. Independent bounded register excursions move whole cells; rhythm
adds landings or breaths without deleting contour endpoints; cycles may cross
bar lines. Phrase development preserves the chosen ordering. Anchored variants
include finger-held upper notes over moving lower notes, and upper/inner
positions can carry a slower accented strand. Every character/meter is eligible.

The realized ladder includes planned seventh chord tones when the seeded color
choice permits. Higher extensions are not fabricated: the harmonic plan remains
authoritative. Individual notes no longer wrap into four pitches. Upper-anchor
holds in arpeggio cells release by the next harmonic bar; the existing dedicated
Held top note family still supplies cross-harmony holds.

Native Arpeggio shape adds Auto and the seven families under Right-hand idea.
It persists, resets to Auto, enters customization/cache identity, and also
constrains arpeggio selections made by Auto right-hand mode. Playback describes
the resolved contour, register motion and rhythm. CLI adds --arpeggio-shape.
See ADR 0007 and README for the contract and controls.

Verification: all 504 dedicated score cases pass, covering all seven families,
six characters, four meters, three seeds, modes, forms, lengths and control
levels. Targeted foreground/pattern tests pass, including actual direction,
held-key overlap and sounded sevenths. Eight complete 32-bar saved-state Kontakt
Noire renders pass audio validation. The installed app is rebuilt; all 44 Python
modules match and all eight saved scores reproduce exactly through its embedded
interpreter. Swift typechecking passes with the existing onChange deprecation.
Audio stays in ignored renders/arpeggio-patterns; score/audio/install reports are
in docs/audit/arpeggio-patterns-*.json. No plugin state or archived score was
changed. The running app session was not restarted. Musical preference still
requires listening; structural and audio checks establish implementation and
signal integrity, not aesthetic quality.

Final regression checkpoint: the full discovered suite passes all 291 tests.
After the final bar-reset/register independence adjustment, the 504-score audit
and all eight audio/install checks above were rerun successfully. The final
focused pattern suite passes nine tests, including two additional assertions
for independent register travel and accented strands. `git diff --check` passes.

## 2026-09-22 — Minor tonal balance after PP-dbdd55a63b4ea6627c17a8e6

Collected the exact archived score and note at 61.858 seconds (“song sounds way
too major for some reason”). E-minor triads were spelled correctly. The archived
v1 arpeggio recall sometimes removed defining tones, and major VI figures sat
higher than tonic figures; those old realization behaviors were already changed
by arpeggio v2. Added a regression that recalled iv actually sounds its triad.

A remaining planning issue reproduced under v2: slow episode presentation took
only the first two chords of a four-chord departure, turning i–VI–iv–i into
repeated i–i–VI–VI and discarding the minor contrast. Dedicated minor presentation
pairs now use i/iv (reversed for rocking/descending) across every character,
meter and foreground idea. Later III/VI and V7 contrast remains. Other modes
retain their established presentation palettes; a preliminary broader change
caused two additional tonal diagnostics, so the final policy is scoped to the
minor tonal-balance evidence. Harmonic plan version is 6.

The source settings change 16 VI bars to iv, leaving 35 i, 31 iv, 10 VI, 4 III,
and 16 V7. This is a musical balance decision, not a prohibition on major chords
in minor keys or a proven objective measure of perceived minor character.
See docs/audit/tonal-presentation-feedback.md for evidence and limits.

Verification: the new regression failed before the fix, then passed. The full
suite passes 295 tests; the final focused harmony/tonality/foreground suite
passes 31 tests. A 480-case differential matrix covers all modes, behaviors,
characters, meters and foreground families: new presentation contracts pass
with no new diagnostic failures. Existing unrelated tonal diagnostics are
retained alongside baseline results in the report. Exact archive, current
pre-fix and fixed full 96-bar Noire renders all pass audio validation. The
installed app is rebuilt; its modules match and the fixed score reproduces
exactly in the embedded interpreter. No archived score, feedback or plugin
state changed; excerpts are in ignored renders/tonal-presentation. Reopen the
app for the new engine; historical playback retains the original performance.

## 2026-09-22 — Contextual modal interchange in the harmonic planner

The harmonic planner may now make one optional borrowed-chord gesture in a
piece. It chooses only an interior bar of a moving, higher-tension phrase whose
neighboring chords support the color with small voice movement. It preserves
the opening head, phrase starts and ends, recalled material, ground, and the
written final cadence. Seeded selection deliberately permits no borrowing.
This is a restrained first vocabulary rather than a random chromatic insertion.

Major, Dorian, and Mixolydian can borrow minor iv; Lydian can borrow bVII; minor
uses a dark Phrygian bII only immediately before its existing V7. This minor
choice respects the recent listening report that repeated major-color chords
made a minor score sound too major. The planner carries the borrowed root,
actual triad pitch classes and Roman label in its frozen Harmony value. Score
realization, bass and Reverie support use those pitches; a sustained accented
non-recalled melodic semitone clash can move to a borrowed chord tone while
short passing notes and thematic hooks retain their identity. The score marks
borrowed bars for inspection. The tonality audit accepts out-of-mode notes only
where that bar's explicitly planned borrowed harmony supports them.

In a 100-seed plan matrix at 48-bar arch / 88-bar refrain with flowing style,
borrowed events appeared in minor 27/42, major 18/25, Dorian 9/9,
Mixolydian 0/18, and Lydian 40/40; no planner failures occurred. Ground had
none in any mode. Mixolydian arch currently has no phrase site meeting this
vocabulary's cadence and voice-leading conditions; the planner leaves it
diatonic. Two matched 48-bar major/minor pairs, with and without borrowing,
rendered through the saved Kontakt Noire state and passed audio validation.
The five-bar listening excerpts and full WAVs are under ignored
`renders/modal-interchange/`. These checks establish correct realization and
signal integrity, not a listener preference verdict.

The borrowing palette and preference for smooth resolution follow Open Music
Theory's modal-mixture chapter and the University of Puget Sound's
borrowed-chord voice-leading principle; the exact phrase gates and frequencies
are our compositional policy:
https://viva.pressbooks.pub/openmusictheory/chapter/modal-mixture/
https://musictheory.pugetsound.edu/mt21c/VoiceLeadingBorrowedChords.html

Verification checkpoint: 18 focused harmony, tonality and Reverie tests pass;
both borrowed scores pass the tonal audit. The full discovered suite ran 296
tests with one unrelated desktop latency failure: its test expects a 0.35-second
visual delay while the current AirPlay output route applies the existing
2-second floor. The app bundle was rebuilt without restarting the running
session. All 44 installed engine modules match source, and its embedded Python
reproduces both saved borrowed scores exactly. Restart the app to load the new
engine in the running playback process. Plugin state was unchanged.

## 2026-09-22 — Replay history while paused

The History sheet disabled every Replay action while a track was paused because
`active` includes the paused state. `Player.replay` used the same broad guard,
even though the desktop command loop accepts a replay while paused and closes
the current output before loading the archived score. Use a replay-specific
availability condition: disable during loading, playing, and stopping, while
allowing replay from paused and idle states. The History button and method share
the condition so UI availability matches execution behavior.

## 2026-09-22 — Voiced-chord shapes, selective color, and upper-note resolution

Voiced chords now establish one of six phrase-level shapes: block, spread,
thumb then upper pair, upper pair then thumb, upward roll, or downward roll.
The native app, CLI, and Python customization offer `chord_shape`; Auto chooses
a stable home shape, uses a related contrast in development, and adds a small
roll at selected moving-section entrances and the changed return. Split attacks
are notated on an eighth-note subdivision;
rolls use tens of milliseconds of finger stagger while retaining the written
beat. The top voice remains the foreground motif. Lower right-hand voices are
chosen as a reachable group from the planned chord quality, rather than
repeating one compact inversion on every attack.

On stable interior harmonies, arpeggios and voiced chords can use a diatonic
ninth, or a sixth when the ninth would form a close semitone with a triad tone.
Planned sevenths remain available. Borrowed chords and cadential arrivals do
not receive derived extensions. These colors are realization choices over the
harmonic planner's existing roots and qualities; the planner still owns chord
selection. A held top note now begins as a chord tone, can sustain into the
next harmony, and occasionally resolves down one or two semitones on a weak
beat when that note forms a prepared suspension. Common-tone holds remain.

Research basis: [Pianote's chord-pattern lesson](https://www.pianote.com/blog/beautiful-chord-patterns/)
demonstrates separating a low note from an upper dyad and reversing that
order. [Berklee's piano voicing guidance](https://online.berklee.edu/takenote/basic-piano-voicing-techniques/)
emphasizes retaining chord quality and placing tensions clearly.
[Open Music Theory on suspensions](https://openmusictheory.github.io/embellishingTones.html)
describes preparation, a held dissonance over new harmony, and stepwise
resolution. The section gates, hand span, and exact attacks here are local
compositional decisions.

Verification: 840 chord cases across six characters, four meters, seven shape
preferences, all five tonal modes, three form choices, and varied texture pass score
timing, reach, collision, dynamic, cadence, and foreground-clash checks.
An additional 120-seed Auto sweep across modes, characters, meters and forms
passes the same checks, including unusual extension/inversion combinations.
Another 144 arpeggio/held-note cases pass the same checks, with 528 prepared
upper-note resolutions and 1,320 color/dissonance events inspected across
those scores. A further 120-piece held-note sweep checked 601 physical
resolutions; all descend one or two semitones. Five full owned-Kontakt Noire renders under ignored
`renders/chord-voicing-vocabulary/` pass audio validation, including the final
Auto chord revision. The app and portable archive build successfully; all 44
installed Python modules match source, and the installed interpreter exactly
reproduces both the final 48-bar Auto chord score and the 32-bar held-note score.
Restart the running app to load the new generator. The full discovered suite
passed 300 tests after the fixed whole-chord register anchor; the final one-line
pedal register correction passed 54 focused tests and the 601-resolution sweep.
No plugin state or generated audio enters Git.

## 2026-09-23 — v0.1.8 release preparation

Package the work since v0.1.7 as v0.1.8. This includes musical extensions,
whole-piece repetition and phrase-ending variation, first-class right-hand
ideas and expanded arpeggio/chord shapes, tonal-balance and borrowed-harmony
work, the History replay fix, and the Orbit/Kaleidoscope visualizers. Release
notes are in `docs/releases/v0.1.8.md`; the maintainer flow is documented in
`docs/RELEASING.md` and linked from README. The earlier complete Noire render
and score audit reports remain under `docs/audit/`; generated WAVs and private
instrument state remain ignored.

The local portable archive build passed: source, installed app and archived
bundle all report 0.1.8. The zip contains no plugin state, sample library or
generated audio. The local native executable is arm64 and its ad-hoc signature
verifies. The release workflow will build its own archive from the pushed tag.
The full discovered Python suite passed all 300 tests in 220.178 seconds, and
`git diff --check` passed.

## 2026-09-23 — Limit the choices used by Auto controls

The macOS settings panel now uses one multi-select control for tonal mood,
character, right-hand idea, arpeggio shape, chord shape, blueprint, meter, and
expression. Selecting one value fixes it; selecting several varies between only those values per piece.
The selectors share one aligned control column. Selections persist in UserDefaults and apply at the next piece boundary.
At least one option must remain selected. Explicit settings ignore the Auto pool.
The desktop protocol carries validated option pools in `auto_options`; the engine
resolves a restricted pool reproducibly per piece using its seed. Unchanged pools
retain their established Auto algorithms and weights. Blueprint Auto still defaults
to Developmental Arch and Refrain & Episodes; Ground Variations can be added in
the same selector. Archived settings now accept the eighth field so replay and subsequent
pieces retain the pool. The native UI was checked with a Mixolydian/Lydian
subset and the previous Major preference was restored afterward. All 300
Python tests pass; a 32-bar Lydian piece rendered through the user-owned
Kontakt Noire passed every audio check (`docs/audit/auto-subsets-audio.json`).
The v0.1.9 app and portable archive were rebuilt and the archive excludes
instrument state, samples, and generated audio.

## 2026-12-18 — PianoDisc output

Added **Output → PianoDisc** for a family PianoDisc player piano that takes
audio over a Bluetooth receiver. The audio-encoded MIDI format is undocumented,
so it was measured from two PianoDisc iQ library MP3s: half-cycle symbols on a
2004.5 Hz square-wave carrier, a marker bit plus MSB-first bytes, and channel-1
note-on/sustain MIDI. Re-encoding the decoded messages reproduced the reference
bursts exactly. The reference files stay out of Git. PianoDisc's decoy notes
(CC21/CC22-bracketed) are not emitted. Status is re-sent after idle gaps for
robustness. The live encoder runs on the existing frame-accurate audio worker,
drains releases on Stop/Pause instead of aborting, and needs no plug-in. Details
and codec checks: docs/PIANODISC.md. The remaining unverified step is playback
on the piano itself.

## 2026-12-18 — PianoDisc listening roadmap proposed

[The PianoDisc roadmap](PIANODISC_ROADMAP.md) tracks the hardware baseline,
shared playback foundations, original generation, playlist recreation and
listening acceptance. The first implementation milestone is pending approval
of the proposed scope and pass criteria. The next check uses the local
Tropical Breeze iQ recording, seed 41 WAV and native app through B06+.

## 2026-12-21 — Virtual piano and offline playing on the Piano radio site

The site can now also play through headphones, on Salamander Grand Piano V3 (CC BY 3.0). The owner asked for this library;
it is an exception, for the web player only, to rendering with user-owned plugins. The Mac app is unchanged.

Tone.js was used directly at first, and replaced the same day (below). `@tonejs/piano` decodes every layer up front (gigabytes on a phone), stops at 32 notes including
pedalled ones, and its loudness jumps down by about 9 dB where one velocity layer hands over to the next. Songs are rendered
ahead to the existing audio element instead of played live, because a locked phone suspends live Web Audio.

Checked in WebKit and Chrome: attacks land 1-3 ms after their time and the backing on the exact sample; loudness rises
steadily with velocity; the seams between rendered chunks differ by at most 2 of 32767; a 260 s piece renders in 2.6 s and a
825 s one in about 10 s on a Mac. With the server stopped, a cold start plays downloaded songs with their backing in both
modes. Not yet checked: a real iPhone, and how it sounds to a listener.

The same day a Felt to Bright slider joined it. It moves the energy above 2 kHz by about 12 dB from end to end and the loudness by
less than 2 dB. It imitates felt with gently struck recordings; a real felt piano would need its own sample pack.

Also added an electric piano, sampled from Jeff Learman's 1977 Rhodes Mark I (jRhodes3d, CC BY 4.0), as a separate 10 MB download.
Checked: attacks within 3 ms, within 10 cents of pitch, steadily louder with velocity, and whole songs about as loud as on the grand.

Tone.js then made way for our own mixer (`web/public/mixer.js`). Repeated WebKit renders of one passage differed in about 1 of 12:
its AudioBufferSourceNode gives silence for a 128-sample block when it can't take its lock, and the note plays on late. No setting
avoids that. The mixer gave identical audio in 112 renders under load, has no seams between chunks, matches plain convolution
for the reverb, and takes as long (a 260 s piece in 2.4 s).

## 2026-12-21 — A Superhuman playlist

22 pieces no two hands could play, in an ordinary playlist: no tab, controls or new interface. They are composed by code in
`scripts/superhuman/` (`inventions`, `grooves`, `classics`) with fixed seeds. `uv run --no-sync python -m scripts.superhuman --install`
replaces them in the library; then run `web/build.py`. *Clair de Lune with Echoes* starts from the MAESTRO recording and keeps its licence.

Limits keep them kind to a real action: 45 onsets in any second, 20 keys held, 125 ms between strikes of a key, velocity 108, and
no note over 45 ms late on the PianoDisc signal. The library's own extremes are 63, 21, 43 ms, 126 and 60 ms. The limits come from
those files, not from a PianoDisc specification.

Checked: all 22 rendered through Noire without silence or clipping, all 22 PianoDisc signals decode to the same events, and the
playlist opens and plays on the local site. The staircase's average pitch and Faster Forever's note rate stay level, so the illusions
are in the notes. Not checked: how any of it sounds to a listener, and how it behaves on the real piano.

## 2026-12-21 — Gospel Piano and Polyrhythms playlists

Two curated playlists from YouTube recordings, transcribed like the rest (`library/jobs/gospel.json` and `patterns.json`, both
`split`). Only solo piano is listed: 7 gospel and 3 polyrhythm videos came back with other instruments and are kept in the library
but left out of the playlists. **Gospel Piano** has 15 hymns and church songs. **Polyrhythms** has 27: Ligeti and Nancarrow études,
Bartók's Bulgarian dances, Reich's Piano Phase, Dan Tepfer, Hiromi and others, plus six generated pieces from
`scripts/superhuman/rhythms.py` (Rhythmicon, Kotekan, Bembé, Two Against Three, a 4-against-6 Nocturne and a Tihai in 7). Those six
are in the library and in Polyrhythms but not in Superhuman, which stays at 22. They meet the same limits and render through Noire.

The listener preferred the recordings to the generated pieces, so new experimental material should come from YouTube first.

## 2026-12-25 — Holiday grown from 25 to 107

82 solo piano recordings from YouTube (`library/jobs/holiday-2.json`, `split`), chosen from song-by-song and broad searches. A song already
in the library got a second version only when the arrangement or performer is clearly different. The listener wants well-known holiday
music here: Hanukkah pieces and little-known carols and classical pieces were taken out. All 82 passed the solo piano check.

Later that day 16 dark-sounding pieces came out (every *Carol of the Bells*, *What Child Is This*, *God Rest Ye*, *We Three Kings* and similar),
leaving 91. The listener wants bright or warm holiday music, not brooding minor-key pieces. They are kept in `.local/removed-holiday-dark`.

## 2026-12-28 — Links in Piano radio

Views, single songs, search, mood and order are in the website's address, all after the `#`. Paths or a plain `?` would reload the page and
stop the music whenever a link is opened where something is playing. A song link opens a page for that song and never plays by itself.
Settings stay on the phone.

## 2026-12-28 — A performer for every song, and links that preview

The library keeps the artist (`composer`) and the `performer` apart for every song from YouTube, 1,872 of 1,958. The 58 Disklavier recordings
(MAESTRO doesn't name its pianists) and the 28 generated pieces have none. Songs from Spotify lists and jazz albums took the credited artist as
performer. 34 well-known songs that were filed under the pianist covering them moved to the original artist, and channel names were reduced to the
person where that was clear. Ids stay as they were, so favorites and old links work. Jazz standards stay under the pianist. The names before this are
in `.local/before-performers`.

Shared songs use a path, `/song/<id>`, because Messages never sees what follows a `#`. It leads on to the view after the `#`. iOS has no way to open
a link in a Home Screen web app, so that would take a native app.

## 2026-12-28 — A record of how each song was made

`library/made.json` holds the date, model, settings and version behind each song's notes, and behind its backing, which can come from another run.
The M1 Max adds a line to `made.jsonl` as each step finishes, and `collect.py` sums it up. It is apart from the manifest, so nothing that plays music
reads it. For 249 older songs it isn't known whether the notes were heard from the recording or a stem, so `heard` is left out.

## 2026-12-29 — The voice first, then the band

Songs with a singer and more than a piano are split twice: Becruily Deux takes the voice, then the six-stem model splits the rest. The listener
compared both on Adele's *Make You Feel My Love* and preferred it. With Deux alone, strings were written down as piano notes. It adds about a
quarter to the time Deux takes. The 20 older songs of this kind were made again; how they were before is in `before-two-step/` on the M1 Max.
The voice and the band are kept apart, so either can be left out on the site.

Two rows of buttons, Both / Piano / Backing and All / Voice / Band, confused the listener. One row replaced them the same day: Piano, Voice and Band,
each on or off.

## 2026-12-29 — Cloudflare R2, if backing tracks outgrow Vercel Blob

Not needed yet: 734 MB of the 900 MB that `web/build.py` allows (`LIMIT`; Vercel Blob is free to 1 GB). Past it, the build leaves the newest backing
tracks off the site and names them. Move when that happens, or if 80 kbps is ever heard as a problem.

- R2's free plan holds 10 GB and doesn't charge for downloads. Vercel's allows 10 GB of downloads a month, and going over either limit blocks Blob for 30 days.
- All 280 tracks at 160 kbps, the library's own quality, would be about 1.4 GB. They would also take twice the phone data and offline space.
- The listener makes the Cloudflare account, a private bucket and its key. The code to change is `web/upload.mjs`, `web/api/band.js`, and `LIMIT` and the
  bit rate in `web/build.py`. Songs stay behind the site's password. Keep the Vercel copy until the new one works.

## 2026-12-30 — A code for each person, and favorites in Turso

Favorites were only in each browser. Now each person can have a code, made with `web/people.mjs`, and their favorites follow them. Codes are typed
rather than sent as links, because an iPhone opens links in Safari, which shares no sign-in with the Home Screen app. The family password was turned
off the same day, once everyone had a code; `SITE_PASSWORD` only signs cookies now.
Turso, because the listener uses it already; the database is this project's own. It holds only people and favorites. Songs stay files, published with
the site, so they load without a database and play offline.

## 2026-12-30 — Pushing to main publishes the site, from this Mac

A pre-push hook runs the usual deploy, so main and the live site match. Vercel's own GitHub connection must stay off: songs and piano sounds aren't
in Git, and the repository is public, so a build from GitHub would publish a site without music. The other way was to keep those files in Vercel Blob
and fetch them in each build. That would work from any machine, but it's a bigger change and would bring Blob to about 810 MB of its free 1 GB.
