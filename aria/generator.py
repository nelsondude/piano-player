"""Continue piano performances with Aria. Runs on the M1 Max; piano_player/aria.py talks to it over SSH.

One JSON request per line on stdin, one JSON reply per line on stdout. The model loads once and the process ends
when stdin closes, so nothing stays behind after the app quits.

    request  {"notes": [[start_ms, pitch, velocity, length_ms]], "pedals": [[ms, 0 or 1]], "seconds", "seed"}
    reply    {"notes", "pedals"} in the same form, timed from the last note of the prompt, or {"error"}
"""
import json
import os
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'aria'))
import mlx.core as mx                                       # noqa: E402
from aria.config import load_model_config                   # noqa: E402
from aria.inference.model_mlx import TransformerLM          # noqa: E402
from aria.model import ModelConfig                          # noqa: E402
from ariautils.tokenizer import AbsTokenizer                # noqa: E402

CONTEXT = 8192                      # tokens the model can look back on, prompt included
CHUNK = 256                         # cache lengths are rounded up to this, so the graph keeps its shape
TEMPERATURE, MIN_P = 1.05, .02      # lower values repeat themselves and play flatter: see docs/ARIA.md
PATIENCE = 40                       # seconds it may take over an ending
FIVE = 5000                         # Aria writes time in blocks of five seconds

tok = AbsTokenizer(config_path=HERE / 'aria/demo/demo-tokenizer-config.json')


def load():
    config = ModelConfig(**load_model_config('medium-emb'))
    config.set_vocab_size(tok.vocab_size)
    model = TransformerLM(config)
    weights = mx.load(str(HERE / 'model/model-demo.safetensors'))
    model.load_weights([(k, v.astype(mx.bfloat16)) for k, v in weights.items()], strict=False)
    model.eval()
    mx.eval(model.parameters())
    return model


def encode(notes, pedals):
    """The prompt as tokens, and the time of its last event. Lengths last until the pedal lifts, as in training."""
    lifts = [t for t, on in pedals if not on]
    holds = [(t, next((u for u in lifts if u > t), t)) for t, on in pedals if on]
    events = sorted([(t, 0, on, 0, 0) for t, on in pedals] + [(t, 1, p, v, d) for t, p, v, d in notes])
    while not events[0][1] and not events[0][2]:
        events.pop(0)
    first, block, tokens = events[0][0], 0, [('prefix', 'instrument', 'piano'), tok.bos_tok]
    for at, is_note, what, velocity, length in events:
        now = at - first
        while now // FIVE > block:
            tokens.append(tok.time_tok)
            block += 1
        onset = ('onset', min(FIVE - 10, round(now % FIVE / 10) * 10))
        if not is_note:
            tokens += [tok.ped_on_tok if what else tok.ped_off_tok, onset]
            continue
        end = next((lift for down, lift in holds if down < at + length < lift), at + length)
        tokens += [('piano', what, min(120, max(10, round(velocity / 10) * 10))), onset,
                   ('dur', min(FIVE, max(10, round((end - at) / 10) * 10)))]
    return tok.encode(tokens + [tok.delimiter_tok]), now


def generate(model, notes, pedals, seconds, seed):
    prompt, start = encode(notes, pedals)
    model.setup_cache(batch_size=1, max_seq_len=CONTEXT, dtype=mx.bfloat16)
    mx.random.seed(seed)

    def step(ids, at):
        end = at + len(ids)
        return model(idxs=mx.array([ids]), input_pos=mx.arange(at, end), offset=at,
                     max_kv_pos=-(-end // CHUNK) * CHUNK - 1)[0, -1]

    # No ending of its own accord: it gets the token for one when the time comes, and closes within seconds.
    bias = mx.zeros(tok.vocab_size)
    for token in (tok.eos_tok, tok.dim_tok, tok.pad_tok, tok.unk_tok, tok.delimiter_tok):
        bias[tok.tok_to_id[token]] = -mx.inf

    new_notes, new_pedals, event, block, now, ending = [], [], None, start // FIVE, 0, False
    logits, at = step(prompt, 0), len(prompt)
    while at < CONTEXT and now < (seconds + PATIENCE) * 1000:
        if not ending and not event and (now > seconds * 1000 or at > CONTEXT - 400):
            ending = True
            bias[tok.tok_to_id[tok.eos_tok]] = 0
            logits, at = step([tok.tok_to_id[tok.dim_tok]], at), at + 1
        scores = (logits.astype(mx.float32) + bias) / TEMPERATURE
        scores = mx.where(scores >= scores.max() + mx.log(mx.array(MIN_P)), scores, -mx.inf)
        pick = mx.random.categorical(scores).item()
        token = tok.id_to_tok[pick]
        if token == tok.eos_tok:
            break
        if token == tok.time_tok:
            block += 1
            now = max(now, block * FIVE - start)
        elif token in (tok.ped_on_tok, tok.ped_off_tok) or token[0] == 'piano':
            event = token
        elif token[0] == 'onset' and event:
            now = block * FIVE + token[1] - start
            if event[0] != 'piano':
                new_pedals.append([now, int(event == tok.ped_on_tok)])
                event = None
        elif token[0] == 'dur' and event:
            new_notes.append([now, event[1], event[2], token[1]])
            event = None
        logits, at = step([pick], at), at + 1
    return dict(notes=new_notes, pedals=new_pedals)


def main():
    replies = os.fdopen(os.dup(1), 'w')     # libraries may print; only replies belong on stdout
    os.dup2(2, 1)
    model = load()
    for line in sys.stdin:
        started = time.time()
        try:
            reply = generate(model, **json.loads(line))
        except Exception as error:
            reply = dict(error=f'{type(error).__name__}: {error}')
        reply['took'] = round(time.time() - started, 1)
        print(json.dumps(reply, separators=(',', ':')), file=replies, flush=True)


if __name__ == '__main__':
    main()
