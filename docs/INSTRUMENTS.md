# Choosing and layering sounds

Choose a plug-in from the **Instrument** selector, then use **Instrument…** to open its actual editor. The selector scans the standard system-wide and per-user macOS VST3 folders, including vendor subfolders. Use **Browse for VST3…** for a custom location. Ample Guitar M Lite (`AGML.vst3`), Serum 2 (`Serum2.vst3`), and Spitfire LABS (`LABS.vst3`) are examples of installed instruments the player can host.

**Play and Stop work while the editor stays open.** During playback, patch and parameter changes affect the live sound; you do not need to close the editor or restart a piece. Close the plugin window—or click **Close instrument**—to save your setup while playback continues.

For piano + strings or another layer, set each Kontakt instrument's MIDI input to **[A] 1** or **Omni**, and its output to **st.1** (the main stereo output). The player sends one generated performance on MIDI channel 1. Balance layers using Kontakt's instrument volume controls. Loading a large new instrument can briefly interrupt a third-party plugin's processing; if the player reports an output error, wait for the samples to load and press Play again. The editor can remain open.

The host processes MIDI in short blocks using the same plugin instance visible in the editor. It sends notes, velocities, sustain, and other release controls on MIDI channel 1. It does not host multiple independent plug-ins at once. VST3 effects are visible in the broad selector but produce a clear “not an instrument plugin” error when selected. Compatibility remains dependent on the instrument plug-in. No substitute sound engine is used.

Some VST3 bundles contain several components. The host scans such a bundle and automatically chooses its first instrument component, skipping effect components. For example, `Serum2.vst3` resolves to **Serum 2**, not **Serum 2 FX**. Command-line users can override this with `--plugin-name "Component Name"`.

## State and recovery

Desktop state is stored privately under `~/Library/Application Support/Piano Player/engine/.local/`. Kontakt 8 keeps the historical `noire.state`; every other selected VST3 gets a separate path-keyed state under `.local/instruments/`, so switching instruments restores the last patch used with each one. The previous changed setup is retained beside its current state, along with its previous manifest when available. The original project `.local/noire.state` remains untouched. App rebuilds seed missing state only, preserving edited sounds.

On first selection, the host captures that plug-in's default state and immediately opens its editor. Choose a preset there and close the editor to save it. The chosen plug-in path is remembered for the next launch.

Closing the editor saves state atomically between audio processing blocks and keeps the plugin loaded. Save errors appear in the player; an empty state cannot replace an existing setup. Quit requests editor close and save before the shutdown deadline. For large racks, close the instrument window before quitting to ensure the save finishes. Plugin state, sample libraries and generated audio stay out of Git.

Live output retains headroom by lowering gain if the instrument becomes too loud. It never raises that gain again within the same playback session, avoiding pumping. Adjust the instrument's own output if the sound is distorted internally. Offline rendering instead uses one downward-only scale factor for the whole file.

Editor lifecycle, composition settings and audio health are recorded in **Help → Show Diagnostics…**. Render reports include instrument/state provenance. The manifest becomes generic after edits because the rack may no longer contain Noire.

References: [Pedalboard plugin editor API](https://spotify.github.io/pedalboard/reference/pedalboard.html), [Kontakt instrument MIDI/output routing](https://docs.native-instruments.com/ni-tech-manuals/kontakt-manual/en/classic-view).
