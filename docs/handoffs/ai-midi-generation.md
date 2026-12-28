# Handoff: AI MIDI generation on the remote M1 Max

Session "Prototype AI MIDI model on remote M1 Max", 2026-12-18. The work started in
Ludovico (`~/Developer/ludovico`) and the scope changed twice mid-session. This handoff
retargets it to Piano Player. Nothing was committed or pushed.

## The user's goal

Build an **alternative end-to-end flow** next to the rule-based composer. An AI model
generates a complete, expressive piano MIDI piece from the user's inputs, and the app
plays it as is. In the user's words: "just ai generate a midi piece based on all the
inputs and play it as is. versus our programatic approach here".

- **Any genre:** "ideally it could do any genre! like i could ask for pop, jazz, classical, new classical, etc."
- **Possibly a separate panel:** "maybe can be in a separate panel in the app? idk". This is still undecided.
- **Inference** runs on the remote M1 Max (64 GB) over SSH, the same `m1max` alias the `remote-stems` skill uses.
- **Output** goes through the existing playback: Kontakt/NOIRE render, MIDI out and PianoDisc.

The session started with a narrower goal: an AI *performer* that re-renders rule-based
MIDI with learned timing and dynamics. That role is now secondary, but it is the part
that has a working prototype.

## Models evaluated

Latencies marked **measured** were measured on the M1 Max today. The others come from
papers and READMEs and are noted as such.

### Generation models (the main role)

| Model | What it is | Genre coverage | Conditioning available | Apple Silicon | Licence | Latency, 2–3 min piece |
|---|---|---|---|---|---|---|
| **Aria** (EleutherAI, ISMIR 2025): [repo](https://github.com/EleutherAI/aria), weights in [`loubb/aria-medium-base`](https://huggingface.co/loubb/aria-medium-base) | 1B LLaMA-3.2-style model trained on ~60k h of transcribed solo-piano *performances*. Outputs expressive MIDI directly. `model-demo.safetensors` adds sustain pedal. | **Piano only**, but across genres: classical, jazz, pop covers and others from YouTube transcriptions. **No genre or style control token.** The genre, composer, form and emotion configs in `config/models/` are embedding/classifier heads, not generation conditioning. | **Prompt continuation only** (`--prompt_midi_path`, `--prompt_duration`). No chords, sections or text. Style is steered by the prompt: give it 10–30 s in the target genre. | **Native MLX backend** (`aria generate --backend mlx`), plus the Disklavier real-time demo `demo/demo_mlx.py`. The duet paper reports 200–300 ms time-to-first-note on M-series. | Apache-2.0 for code and weights. The Aria-MIDI dataset is CC-BY-NC-SA. | **Measured** (MLX, fp32, `model-gen` checkpoint, 30 s prompt): **75–79 tokens/s**, about 3 tokens per note. 1,536 tokens took 21.7 s wall-clock and produced 508 notes, or 53 s of new music, about 2.5× faster than real time. 512 tokens took 8.8 s for 26 s of music. A 2.5-minute piece is about 4,500 tokens, so roughly **60 s**. That fits the 8,192-token context with the prompt, but is not yet tested at that length. The gen checkpoint emitted **no CC64**, so pedal needs the demo checkpoint or a pedal planner. |
| **Anticipatory Music Transformer** (Stanford CRFM, TMLR 2024): [repo](https://github.com/jthickstun/anticipation), [`stanford-crfm/music-medium-800k`](https://huggingface.co/stanford-crfm/music-medium-800k) | 360M GPT-2-style model on Lakh MIDI. Supports **infilling**: you give "control" events and it writes around them. | Multi-genre and multi-instrument (Lakh is mostly pop/rock). **No genre token.** | The strongest structural control of the candidates. Pin notes as anticipated controls, such as a chord skeleton or a melody, and it infills the rest, including accompaniment given a melody. **No velocity tokens**: timing is at 10 ms resolution, but dynamics must come from elsewhere. Context is 1024 tokens (about 341 notes), so a 3-minute piece needs windowed generation. | PyTorch / HF `transformers`. MPS should work as a generic GPT-2, but this is **not verified**. | Apache-2.0. Lakh content has mixed copyright, and the authors warn outputs may infringe. | Not measured. |
| **Moonbeam** (2025): [repo](https://github.com/guozixunnicolas/Moonbeam-MIDI-Foundation-Model) | 309M and 839M MIDI foundation model, 81.6k h of piano, guitar, drums and multitrack, in both performance and score MIDI. | Multi-genre. The paper describes prepending genre and key as conditions for fine-tuning. | A conditional branch exposes `--if_add_chords_in_transformer` and metadata flags. **The conditional and infilling checkpoints are still "TODO" links**, so only the pretrained base is available. | Recipes are CUDA, `torchrun` and bf16. No MPS mention. | Apache-2.0 code. Weights licence not stated. | Not measured. |
| **MIDI-RWKV** (2025, [arXiv 2506.13001](https://arxiv.org/abs/2506.13001)) | 35M RWKV-7 model for bar-level infilling on GigaMIDI. | Multi-genre. No genre token. | Per-bar controls for note density, note durations and polyphony. Infills one track-section at a time. | rwkv.cpp, CPU-friendly. No Apple notes. | Code and weights are open per the paper, but no licence is stated and no repo link was found. | The paper says "slightly" slower than CA. |
| **Composer's Assistant 2** (Malandro 2024): [repo](https://github.com/m-malandro/composers-assistant-REAPER) | 54M T5 multi-track infilling model built into REAPER. | Trained only on permissively licensed MIDI, so it is strongest at **classical, choral and folk**. Can be fine-tuned on a few files. | Eight fine-grained controls per track-measure, including note density and polyphony. | PyTorch. Small enough for CPU. | **MIT**, with clean training data. | Not measured. |
| **MIDI-GPT** (Pasquier et al. 2025) | 20M GPT-2 model for bar/track infilling. Used in the Teenage Engineering OP-Z. | Multi-genre. **Has a style/genre attribute.** | Instrument, style, note density, polyphony and duration. | PyTorch. | Open RAIL-M. | Not measured. |

Not checked yet: text-to-MIDI models such as *text2midi* and *MIDI-LLM*. They are the
obvious fit for "ask for pop, jazz, classical" from a text box. Research these first
in the new session, and verify any claim about them rather than relying on memory.

### Performer models (secondary role: re-render a composed score)

| Model | Input | Output | Licence | Apple Silicon | Latency |
|---|---|---|---|---|---|
| **PianoFlow-base** (SyMuPe, ACM MM 2025 Outstanding Paper): [repo](https://github.com/ilya16/SyMuPe), [`SyMuPe/PianoFlow-base`](https://huggingface.co/SyMuPe/PianoFlow-base), 24.5M params | **Quantized score MIDI**. No MusicXML or alignment needed. | Per-note velocity, onset timing, duration, and sustain-extended duration (not CC64). | Code Apache-2.0. **Weights CC BY-NC-SA 4.0**, so personal use only. | MPS works with a float64→float32 patch (included in the prototype). | **Measured** on 1,536–1,540-note, ~2:50 pieces: **3.96–4.23 s inference on MPS; 4.3–4.6 s full round trip** over the Tailscale SSH tunnel. Model load 0.5 s. CPU: 5.1 s for a 721-note, 88 s piece (about 140 notes/s). |
| VirtuosoNet ([jdasam/virtuosoNet](https://github.com/jdasam/virtuosoNet), Apache-2.0) | MusicXML | Velocity, timing, pedal | Apache-2.0 | Not tested | Won the RenCon 2025 live round |
| midihum ([erwald/midihum](https://github.com/erwald/midihum)) | MIDI | Velocity only (XGBoost) | GPL-3.0 | CPU | Not measured |
| score-to-audio `m2m` (NII, ICASSP 2025) | Aligned score MIDI | Expressive MIDI | Apache-2.0 code, CC-BY-4.0 weights | Not tested | Evaluation script only; no inference CLI |

What the PianoFlow measurements showed:

- **It must be fed a quantized score.** Given an already-humanized export, it stretched an 88 s piece to 195 s.
- **Its rubato is classical-romantic.** Raw beat-tempo CV is 0.19–0.32, against about 3.9% tempo variance for the Nuvole Bianche reference in Ludovico's `analysis/`.
- **Raw output is louder** (mean velocity 72 against 48 in the score).
- **The prototype tames all three.** It smooths the tempo curve and scales it to 0.35, giving a beat CV of 0.06–0.08. It keeps the score's dynamic arc and adds only the model's local velocity shaping, giving 49 ± 11. It re-times the source pedal onto the performed onsets.
- **Same seed, MPS:** onsets agree within 3 ms, but a few velocities differ, so outputs are near-deterministic rather than bit-identical.

## Recommendation

1. **Generation flow: start with Aria on MLX.** It is the only candidate that runs natively on MLX, outputs expressive piano performance MIDI directly (velocity, timing, and pedal with the demo checkpoint), and has a permissive licence. It plays "as is" without a separate humanizer. The trade-offs:
   - **No genre control.** "Pop / jazz / classical" has to come from a **genre prompt library**: a few 15–30 s seed MIDIs per genre. Piano Player could render its own styles as seeds, and Aria-MIDI or AMT transcriptions can supply other genres. The user picks a genre and the service continues from that prompt.
   - **No key, chord or section conditioning.** Approximate it by generating N variations and **rejection-sampling** against the requested key and progression (chroma match per bar), then trimming or looping to length. Piano Player's harmony code can score the candidates.
2. **If structure must be enforced** (a given progression or sections), prototype **AMT infilling** next. Pin a chord skeleton generated by Piano Player as controls, let AMT write the texture, then add dynamics with PianoFlow or Piano Player's expression pass, because AMT has no velocity.
3. **If text prompts across many genres matter most**, research text-to-MIDI models before committing. They are unverified so far and may beat the prompt-library workaround.
4. **Keep PianoFlow as an optional "AI performer" pass** on rule-based pieces. It works today, but its weights are non-commercial.

## Prototype: what exists and where

All files are **uncommitted** in the Ludovico working tree (`~/Developer/ludovico`, branch `main`, no worktree). Other sessions also have uncommitted engine changes there; these files touch none of them.

| Path | Purpose |
|---|---|
| `~/Developer/ludovico/tools/ai_performer/ludovico_ai_performer/render.py` | PianoFlow wrapper. It applies the MPS float32 patch, matches score and performance notes per pitch in order (hands preserved, 0 unmatched in tests), builds the per-beat tempo map from smoothed rubato, adds clipped micro-timing, uses relative velocity, and re-times the source CC64 legato pedal onto performed onsets. |
| `…/ludovico_ai_performer/server.py` | FastAPI service: `GET /health` and `POST /v1/perform` (body is the score MIDI, response is the performed MIDI, stats in the `X-Ludovico-Render` header). Binds to 127.0.0.1 and refuses a non-localhost bind without `LUDOVICO_AI_TOKEN`. |
| `…/tools/ai_performer/client.py` | Stdlib-only CLI with a PEP 723 header. `--ssh m1max` opens a temporary `ssh -N -L` tunnel. |
| `…/tools/ai_performer/deploy.sh` | `sync` / `start` / `stop` / `status` on the M1 Max. It runs `uv sync` in `~/ludovico-ai/ai_performer` and starts the service under `caffeinate -w`. |
| `…/tools/ai_performer/pyproject.toml` | Separate uv project: Python 3.12, `symupe==1.1.0`, `numba` (an undeclared symupe dependency), torch, mido, fastapi, uvicorn. |
| `…/tools/ai_performer/export_score.ts` | Ludovico-specific. Writes a quantized score MIDI (humanization bypassed) from a project JSON or `preset:ID`. |
| `…/tools/ai_performer/README.md` | Options table and usage. |

What is on the M1 Max:

- `~/ludovico-ai/ai_performer/`: the deployed service and its `.venv`.
- `~/ludovico-ai/aria/`: Aria clone at `c2f67bc`, synced with `--extra all --extra demo` (mlx 0.25.2). It carries **two local fixes** that upstream's `aria generate --backend mlx` needed today:
  - torch is pinned to 2.9.1 in its `.venv`, because torch 2.16 removed `torch.jit.script`, which `aria/model.py` uses;
  - `aria/inference/sample_mlx.py` passes `max_kv_pos=input_pos[-1].item()` to the model, which upstream's CLI sampler omits (marked `# local fix`).
- `~/ludovico-ai/aria-out-512/`, `aria-out-1536/`: benchmark outputs that continue a PianoFlow-performed Ludovico "Nuvole Bianche" piece.
- `~/ludovico-ai/ckpt/model-gen.safetensors`: the 2.6 GB Aria generation checkpoint.
- `~/ludovico-ai/.venv-probe` and `probe*.py`: throwaway probes that can be deleted.
- Remote internet worked today (PyPI and Hugging Face both returned 200), and there is 345 GB free.

### Runnable now (from `~/Developer/ludovico`)

```bash
tools/ai_performer/deploy.sh start          # starts PianoFlow service on m1max:127.0.0.1:8765
uv run tools/ai_performer/client.py --ssh m1max health
uv run tools/ai_performer/client.py --ssh m1max perform SCORE.mid -o OUT.mid --seed 7 [--set rubato=0.5 --set velocity=model]
tools/ai_performer/deploy.sh stop
```

The input must be a *quantized* two-track score MIDI with Left Hand and Right Hand
tracks, one tempo, and optional CC64. A Piano Player score qualifies only if you export
it **before** its expression pass.

Aria on the M1 Max:

```bash
ssh m1max 'cd ~/ludovico-ai/aria && mkdir -p ../out && .venv/bin/aria generate --backend mlx \
  --checkpoint_path ../ckpt/model-gen.safetensors --prompt_midi_path PROMPT.mid \
  --prompt_duration 30 --variations 1 --temp 0.98 --min_p 0.035 --length 1536 --save_dir ../out'
```

## Plugging into Piano Player

Piano Player's piece is a dict. Keys used across the code include:

- `notes`: `[{pitch, velocity, start, duration}]`, in seconds;
- `pedals`: `[{time, value}]`;
- `duration`, `tempo_map` (`[{beat, bpm}]`, read by `ScoreClock.from_piece`), `meter`, `bars`, `seed`, `tonic`, `mode`, `customization`, `story`, `character`, `blueprint` and `journey`.

`render.messages(piece)` turns `notes` and `pedals` into timed `mido` messages, which feed
`live.MidiSequence` (Kontakt render, `desktop.py` around line 556), `_midi_output.schedule(...)`
and the PianoDisc path. `render.export_midi` rebuilds bar positions from `tempo_map`.

So an AI piece only has to become that dict:

1. **Service.** Add a generation endpoint next to `/v1/perform` (or a new service), such as `POST /v1/generate {genre, key, bpm, meter, bars|seconds, seed, progression?}` returning MIDI. Run Aria MLX behind it and keep the model warm. Re-use the deploy and tunnel pattern above.
2. **Adapter** (new module, for example `piano_player/ai_generate.py`). Convert the MIDI to the dict: notes in seconds, CC64 into `pedals`, `duration`, and `tempo_map`. Aria's output is free-time performance MIDI with no beat grid. Either write a constant `tempo_map` at the requested bpm, accepting that bar lines are nominal, or beat-track the output. Fill the remaining keys (`tonic`, `mode`, `story`, `character` and so on) with neutral values, or make the consumers tolerate their absence. **Check `validate.py`, `history.py` (replay) and the desktop visualizers for required keys.** Hands don't matter for playback; split by pitch or leave them alone.
3. **Entry point.** `desktop.py` composes through `_piece(settings, …)` inside the playback worker. An AI mode fits as an alternative `_piece` source, selected by a new `mode`/style value or a separate command. Generation takes seconds, so hook it into the existing `prepare`/`anticipate` prefetch so the next piece is generated while the current one plays.
4. **Fallback.** If `GET /health` fails within about 2 s, or the tunnel can't open, fall back to the rule-based `compose()` and tell the user that the AI generator is offline. Never block playback on the remote host.
5. **Store, don't regenerate.** MPS sampling isn't bit-exact, so save the generated MIDI or dict in history with `{model, checkpoint hash, prompt id, seed, params}`, so that replay is exact.

**UI suggestion (undecided).** A separate "AI Generate" view in the desktop app with a
genre picker (prompt library), key, tempo and length, plus optional "use my progression
and sections" for the rejection-sampling filter. The output joins the same queue,
transport and outputs. The alternative is to add "AI" as one more style or mode in the
existing selector, which is less UI but mixes two very different engines in one control.

## Open questions and next steps

- **Measure Aria end to end** for a full 2–3-minute piece. A 2–3 min piano piece is roughly 1,500–3,000 notes, at about 3 tokens per note. The 8,192-token context will likely need chunked continuation for the longer end.
  So far only up to 1,536 tokens (53 s of output) has been measured. Also try the bf16/fp16 MLX dtype (`DTYPE = mx.float32` in `sample_mlx.py`), which should be up to about 2× faster, and try `model-demo.safetensors` for pedal.
- **Build the genre prompt library.** Decide where the seed MIDIs come from, and confirm that their licences allow use as prompts.
- **Research text-to-MIDI models** (text2midi, MIDI-LLM and newer ones) for real genre or text conditioning, then decide between them and Aria with prompts.
- **Prototype the key/progression rejection filter** against Aria variations and measure the accept rate.
- **Decide on the panel versus a mode.**
- **Licensing.** PianoFlow weights are non-commercial. Aria and AMT are Apache-2.0, with dataset caveats. CA2 is MIT with clean data.
- **Cleanup.** Ludovico's `tools/ai_performer/` is uncommitted. Decide whether to keep it there, move the reusable service parts into Piano Player, or delete it. The remote service is **stopped**; restart it with `deploy.sh start`.

Sources: [Aria](https://github.com/EleutherAI/aria),
[Aria-Duet / Ghost in the Keys](https://arxiv.org/abs/2511.01663),
[Anticipatory Music Transformer](https://github.com/jthickstun/anticipation),
[Moonbeam](https://github.com/guozixunnicolas/Moonbeam-MIDI-Foundation-Model),
[MIDI-RWKV](https://arxiv.org/abs/2506.13001),
[Composer's Assistant 2](https://arxiv.org/abs/2407.14700),
[MIDI-GPT](https://openreview.net/pdf?id=O54TfgHkL5), [SyMuPe/PianoFlow](https://github.com/ilya16/SyMuPe),
[RenCon 2025](https://arxiv.org/html/2605.02059), [midihum](https://github.com/erwald/midihum),
[score-to-audio](https://github.com/nii-yamagishilab/score-to-audio).
