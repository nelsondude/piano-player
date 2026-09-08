# Meter and phrasing

The player composes in **4/4**: four quarter-note beats per bar. There is no meter setting. Pace changes speed, not the number of beats. Expressive rubato stretches time together across the hands; it does not add or remove beats. Triplet accompaniment divides each beat into three notes, still within 4/4.

Normal player arrangements use two-bar units, with a four-bar developmental sentence ending in the single-bar climax. Four-bar phrases may have two-bar extensions. The closing cadence moves from dominant to tonic, with time for the final melody note to settle. Deliberate rests, syncopation and brief ornaments remain part of the performance.

For debugging, score JSON includes `meter`, `tempo_map`, bar boundaries, score beats and actual performed times. Render reports now check the score clock and structural melody subdivisions. Exported MIDI includes the real tempo map and time signature. Reproduce the ten-seed audio audit with `uv run python -m scripts.verify_meter`.

Explicit odd or minimum-length CLI pieces can have compressed phrases; every bar remains 4/4. The player itself selects even, longer forms.

The UI explicitly identifies 4/4. Every note role is now checked: duple attacks use binary subdivisions, and only `accompaniment-triplets` uses thirds of a quarter-note beat. Quiet replies and ornaments also have notated positions. Note lengths remain expressive articulation, and sustain may cross a barline; neither changes meter. The validator rejects incorrect meter labels, arbitrary off-subdivision notes, displaced barlines, misplaced bass downbeats and discrepancies between the score clock and performed timing. It does not infer a time signature from an audio waveform or claim that silence must sound like a metronome.
