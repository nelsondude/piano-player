# Choosing and layering sounds

Click **Instrument…** to open the connected instrument's actual editor. **Play and Stop work while it stays open.** During playback, patch and parameter changes affect the live sound; you do not need to close the editor or restart a piece. Close the plugin window—or click **Close instrument**—to save your setup while playback continues.

For piano + strings or another layer, set each Kontakt instrument's MIDI input to **[A] 1** or **Omni**, and its output to **st.1** (the main stereo output). The player sends one generated performance on MIDI channel 1. Balance layers using Kontakt's instrument volume controls. Loading a large new instrument can briefly interrupt a third-party plugin's processing; if the player reports an output error, wait for the samples to load and press Play again. The editor can remain open.

The host processes MIDI in short blocks using the same plugin instance visible in the editor. It does not run separate compositions for each Kontakt layer or host multiple independent plugins at once. Compatibility remains dependent on the connected instrument plugin. No piano engine is substituted.

## State and recovery

Desktop state is stored privately at `~/Library/Application Support/Piano Player/engine/.local/noire.state`. The historical filename remains the same even for electric piano or a layered rack. The previous changed setup is retained as `noire.previous.state`, alongside its previous manifest when available. The original project `.local/noire.state` remains untouched. App rebuilds seed missing state only, preserving your edited rack.

Closing the editor saves state atomically between audio processing blocks and keeps the plugin loaded. Save errors appear in the player; an empty state cannot replace an existing setup. Quit requests editor close and save before the shutdown deadline. For large racks, close the instrument window before quitting to ensure the save finishes. Plugin state, sample libraries and generated audio stay out of Git.

Live output retains headroom by lowering gain if the instrument becomes too loud. It never raises that gain again within the same playback session, avoiding pumping. Adjust the instrument's own output if the sound is distorted internally. Offline rendering instead uses one downward-only scale factor for the whole file.

Editor lifecycle, composition settings and audio health are recorded in **Help → Show Diagnostics…**. Render reports include instrument/state provenance. The manifest becomes generic after edits because the rack may no longer contain Noire.

References: [Pedalboard plugin editor API](https://spotify.github.io/pedalboard/reference/pedalboard.html), [Kontakt instrument MIDI/output routing](https://docs.native-instruments.com/ni-tech-manuals/kontakt-manual/en/classic-view).
