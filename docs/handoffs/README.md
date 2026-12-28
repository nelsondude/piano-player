# Session handoffs (2026-12-18)

These handoffs were written when work was consolidated around Piano Player. Start any new session from `~/Developer/2026/piano-player`; the repo was moved here from `~/Documents/ChatGPT/piano-player`.

| Handoff | Session | Status when written |
|---|---|---|
| [sustain-pedal-and-ludovico-expression.md](sustain-pedal-and-ludovico-expression.md) | Sustain pedal usage in piano output | Written. Has the **pedal-silence fix to do next** in Piano Player, plus uncommitted Ludovico pedal/tempo/dynamics work. |
| [pianodisc-bluetooth-output.md](pianodisc-bluetooth-output.md) | Piano Player Bluetooth PianoDisc output | Written. Covers the uncommitted PianoDisc output work in this repo. |
| [pianodisc-bridge.md](pianodisc-bridge.md) | Realtime MIDI → PianoDisc bridge for Ableton | Written. Covers `~/Developer/pianodisc-bridge` (vendors `piano_player/pianodisc.py`). |
| [ai-midi-generation.md](ai-midi-generation.md) | Prototype AI MIDI model on remote M1 Max | Written. Covers an any-genre AI generation flow on the M1 Max, retargeted to Piano Player. |
| [relaxing-radio.md](relaxing-radio.md) | Relaxing piano radio station for the Disklavier | Written on its behalf (the session was stopped). Its radio code is uncommitted in Ludovico; playlist conversion is not started. |

Suggested order: fix pedal timing and confirm the pedal on the real piano first, since everything else is judged by ear on that piano. Then multi-genre generation and playlist conversion, run as the orchestrated plan the user starts the next session with.
