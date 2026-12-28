# Aria

New piano music from [Aria](https://github.com/EleutherAI/aria), a model trained on about 60,000 hours of transcribed solo piano.
It runs on the M1 Max. The Mac app asks for pieces live; the website gets a small station of them.

```sh
zsh aria/deploy.sh                                   # set up or update the M1 Max
zsh aria/deploy.sh remove                            # delete everything there
uv run python -m piano_player.aria jazz              # one piece, as MIDI
uv run --no-sync python web/station.py               # new pieces for the website, published
```

| Where | File | Does |
| --- | --- | --- |
| M1 Max, `~/piano-player` | `aria/generator.py` | Loads the model, continues a performance |
| MacBook | `piano_player/aria.py` | Picks a library piece to start from, asks over SSH, makes a playable piece |
| MacBook | `piano_player/desktop.py` | The `aria` command: plays, and has the next piece written meanwhile |
| MacBook | `web/station.py` | Refills the website's station |

The app opens one SSH connection and the model stays loaded until the app quits. There is no server, port or login item on the
M1 Max. Its address is the SSH name `m1max`; set `ARIA_HOST` for another.

## How a piece is made

Aria continues music rather than starting from nothing, and does best after something well played. It gets the first 25 seconds of a
library piece in the chosen style, and only what it adds is played. The title says which: *After New Home by Austin Farwell*.

## Storage

The app keeps Aria's pieces in History like its own: the last 25, plus any that are rated or have notes. The website keeps 28.

## What makes it sound good

Compared on ten library pieces: Aria and the pianist each continue the same opening for 90 seconds (2026-12-28).
Each pair is the first and second 45 seconds.

| | Pianist | Temperature 0.98 | Temperature 1.05 (used) |
| --- | --- | --- | --- |
| Phrases that repeat | 15%, 11% | 29%, 46% | 15%, 19% |
| Spread of loudness | 12.8, 13.4 | 10.9, 11.2 | 12.4, 12.8 |
| Notes in key | 92%, 91% | 97%, 98% | 93%, 95% |
| Notes a second | 7.0, 7.5 | 6.1, 5.9 | 7.0, 6.7 |
| Pedal moves a second | 0.9, 1.0 | 1.6, 1.5 | 1.5, 1.8 |

- **Sampling.** Cautious settings loop and flatten out. Temperature 1.05 with min-p 0.02 stays closest to the pianists.
- **Endings.** Aria rarely stops by itself. After about 2.5 minutes it gets its own token for an ending (`<D>`) and closes the piece.
- **The pedal checkpoint.** It writes pedal, and its authors tuned it on their cleaner recordings. The plain one wrote no pedal.
- **Dynamics.** Aria has 12 loudness levels; `performance()` spreads notes within a level so repeated notes differ.
- **Short continuations.** It drifts as it goes, so pieces stay around 2.5 minutes.

Ten pieces is a small test, and these numbers describe style. Whether a piece is good is decided by listening. The pedal still moves
more often than a pianist's; change it only if that is heard.
