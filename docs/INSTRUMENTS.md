# Choosing and layering sounds

Click **Instrument…** in Piano Player to open the editor of the connected instrument plugin. Playback stops before it opens. In Kontakt, replace the current instrument, choose another snapshot, or add instruments to the rack. Close the plugin window—or click **Done** in Piano Player—to save the rack and prepare fresh music. Then press Play.

For piano + strings or another layer, set each Kontakt instrument's MIDI input to **[A] 1** or **Omni**, and its output to **st.1** (the main stereo output). The player sends the generated performance on MIDI channel 1. Balance the layers using Kontakt's instrument volume controls; layered or louder patches may require lower levels. If the audio validator reports clipping, lower the instrument output in the editor and try again.

The editor is the actual plugin UI, including Kontakt's browser and rack. This works with the compatible instrument plugin connected to the engine; it does not run multiple separate plugin instances or route separate compositions to different channels. Layers inside Kontakt play the same generated performance. The current engine renders ahead, so patch edits apply after closing the editor and starting playback; this is not live parameter tweaking during a playing piece or a live keyboard host.

## State and recovery

Desktop state is stored privately at `~/Library/Application Support/Piano Player/engine/.local/noire.state`. The historical filename remains the same even if the rack contains an electric piano or several instruments. The previous changed setup is retained as `noire.previous.state`, alongside its previous manifest when available. The original project `.local/noire.state` remains untouched. App rebuilds seed missing state only, preserving your edited rack.

Closing the editor saves state atomically, invalidates prepared audio and keeps the plugin loaded. Save errors appear in the player; an empty state cannot replace an existing setup. Quit requests the editor to close and save before the existing shutdown deadline. Prefer **Done** before quitting when making changes to a large rack. No plugin state, sample libraries or rendered music is committed.

Editor lifecycle and state hashes are recorded in the existing local diagnostics log. The provenance manifest becomes generic after edits because the rack may no longer contain Noire.

References: [Pedalboard plugin editor API](https://spotify.github.io/pedalboard/reference/pedalboard.html), [Kontakt instrument MIDI/output routing](https://docs.native-instruments.com/ni-tech-manuals/kontakt-manual/en/classic-view).
