# Make it yours

Choose a Character, open **Personalize**, adjust a little, and press Play. Stop playback before changing musical controls. Settings are remembered between launches and apply to the whole continuous session. The player prepares a fresh piece after a change; Play reuses it when ready.

| Control | What changes | Try it when… |
| --- | --- | --- |
| Character | The overall way of playing: pulse, accompaniment, breathing and development | You want a different musical starting point |
| Pace | Slower or quicker, up to 20% either way; expressive breathing remains | A character feels too slow or hurried |
| Texture | Less or more accompaniment around the same main idea | You want more space, or a fuller sense of motion |
| Touch | How firmly the keys are struck, with the buildup still more emphatic | You want softer intimacy or a stronger attack |
| Coherence | How often complete recognizable phrases return | You want a clearer recurring theme, or more exploration |
| Volume | Listening level, adjustable during playback | It is simply too loud or quiet |
| Instrument… | The connected instrument's own window | You want different patches, layers, or tone settings |

**Instrument…** can stay open while playing; its sound edits are heard live. Musical controls are still adjusted while stopped.

**Reset to defaults** restores the character's neutral Pace, Texture and Touch, plus Coherence 0.7. It leaves your instrument, character and listening volume alone.

Character starting points: **Spacious** leaves long silences; **Lyrical** foregrounds the melody; **Flowing** builds rolling motion; **Driving** has a quicker rhythmic pulse; **Unfolding** begins slowly and gathers speed. **A little of everything** varies characters between pieces while retaining your personalization.

Some useful combinations (slider positions measured from the left):

- **Intimate:** Lyrical, Pace near the middle, Texture about a quarter, Touch about a quarter, Coherence about three quarters.
- **Restless:** Driving, Pace slightly right of center, Texture around two thirds, Touch around two thirds, Coherence near the middle.
- **Slow bloom:** Unfolding, neutral Pace, Texture slightly left of center, gentle Touch, higher Coherence.

Start by moving one control. A new piece is generated after changes, so the melody itself will differ; for an exact comparison, render the same seed from the command line:

```sh
./play render --seed 710 --style flowing --pace .4 --texture .2 --touch .2 --output renders/intimate
./play render --seed 710 --style flowing --pace .75 --texture .8 --touch .65 --output renders/sparkling
```

All three new controls accept 0–1, with 0.5 neutral. They do not change harmony or the main tune for a fixed seed. Texture preserves composed silences and cadences. Quiet renders retain their original level; if a louder instrument would overload the host gain, the renderer reduces the entire piece uniformly to leave headroom. This preserves dynamics and cannot repair distortion already produced inside an instrument.

For iteration, **Help → Show Diagnostics…** records the seed, character, coherence and all three settings for each composition. Live health records processing time and effective gain. Full offline render reports include requested and effective gain, and the peak before headroom adjustment. See [INSTRUMENTS.md](INSTRUMENTS.md) for Kontakt layering.
