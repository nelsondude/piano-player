# PianoDisc output

**Output → PianoDisc** plays a PianoDisc player piano directly. Piano Player
streams PianoDisc's audio-encoded MIDI to the macOS default output, so a
Bluetooth receiver (or a cable) on the piano's CD/audio input carries the
performance to the piano's own keys and pedal. No instrument plug-in is loaded.

## Setup

1. Connect the Mac to the Bluetooth receiver on the piano and select it in
   Control Center → Sound (or plug a 3.5 mm → RCA cable into the piano's audio
   input).
2. In Piano Player choose **Output → PianoDisc** and press Play.
3. Use a normal listening volume on the Mac, about the level that works from the
   iQ app on a phone. The app's own volume slider is disabled because the data
   level is fixed.

Stop and Pause send note and pedal releases and let them drain to the piano
before closing the output. Each start sends one second of idle carrier first so
the piano's decoder can lock on.

## Signal format

The format is undocumented. It was measured from PianoDisc iQ library MP3s
(not stored in this repository) and checked by re-encoding their decoded
messages: all 6,854 messages in a 4-minute reference decoded identically, and
the bursts matched symbol for symbol.

- Left channel: accompaniment audio (Piano Player sends silence).
- Right channel: a continuous square wave, about 0.115 peak (−19 dBFS).
- Symbols are half-cycles: a long half-cycle (11 samples at 44.1 kHz, 1/4009 s)
  is 0, a short one (5.5 samples) is 1. Idle is all zeros, a 2004.5 Hz carrier.
- A byte is a 1 marker bit and then eight data bits, MSB first, with no stop bit.
  Bytes in a burst follow each other directly.
- The bytes are MIDI on channel 1: note-on (velocity 0 = release) and on/off
  sustain (CC64). Reference material also brackets loud decoy notes with
  CC21 *n* … CC22 *n*, which the piano ignores. Piano Player sends no decoys.
- PianoDisc's encoder keeps running status across idle gaps. Piano Player re-sends
  the status after any idle gap, which is equally valid MIDI and recovers
  sooner if a lossy link drops a byte.

`piano_player/pianodisc.py` holds the streaming encoder, a reference decoder for
tests, and a file encoder:

```sh
uv run python -m piano_player.pianodisc performance.mid pianodisc.wav
```

The resulting WAV can be played to the piano from any player, which helps check
the link without the app.

## Evidence and limits

Encoder output decodes identically after SBC (192–328 kbps, 44.1 and 48 kHz),
MP3 128 kbps joint stereo, and Apple AAC 128–256 kbps. Like PianoDisc's own
signal, AAC can add junk decodes where the signal is cut off abruptly. Opus at
96 kbps lost messages. This decoder is ours, not the piano's, so the final check
is playback on the piano.
