# Tony Stark

> "Hey JARVIS, open everything."

A double-clap detector that launches your entire workspace like Tony Stark suiting up. Clap twice, and your folders, apps, browser tabs, and soundtrack all fire up with a cinematic boot sequence.

![Python](https://img.shields.io/badge/Python-3.10+-blue) ![Windows](https://img.shields.io/badge/Platform-Windows-lightgrey) ![License](https://img.shields.io/badge/License-MIT-green)

## What happens when you clap

```
👏👏  Double clap detected!

    ████████  ██████  ███   ██ ██   ██    ███████ ████████  █████  ██████  ██  ██
       ██    ██    ██ ████  ██  ██ ██     ██         ██    ██   ██ ██   ██ ██ ██
       ██    ██    ██ ██ ██ ██   ████     ███████    ██    ███████ ██████  █████
       ██    ██    ██ ██  ████    ██           ██    ██    ██   ██ ██   ██ ██ ██
       ██     ██████  ██   ███    ██      ███████    ██    ██   ██ ██   ██ ██  ██

                         I  N  D  U  S  T  R  I  E  S

                             "Let's cook."

  J.A.R.V.I.S. ONLINE — Initializing workspace...

  SYSTEM [██████████████████████████████] 100% ✓

  📂  Opening folder: Documents
  📂  Opening folder: Desktop
  🌐  Chrome → https://github.com

  ✅  All systems online.
```

## Quick Start

```bash
# 1. Install dependencies
pip install sounddevice numpy

# 2. Double-click the bat file
Tony Stark.bat

# 3. Clap twice 👏👏
```

## Setup

Everything you need to customize is in the **CONFIGURATION** section at the top of `double_clap.py`:

### 1. Microphone
```python
CLAP_THRESHOLD = 0.12   # Lower = more sensitive (try 0.08 for quiet mics, 0.20 for loud ones)
```
The script shows a real-time volume monitor — use it to find your sweet spot.

### 2. What to open
```python
ACTIONS = [
    {"type": "folder",  "path": r"C:\your\project\folder"},
    {"type": "program", "path": r"C:\Program Files\VSCode\Code.exe"},
    {"type": "chrome",  "urls": ["https://github.com", "https://stackoverflow.com"]},
]
```

### 3. Music
Drop any `.wav` file in the same folder and configure it:
```python
SONGS = [
    {
        "file": "your_song.wav",
        "start": 15000,      # start at 15 seconds
        "end": 45000,         # end at 45 seconds
        "fade_out": 2000,     # 2 second fade out
        "delay": 0,           # play immediately (or delay N seconds)
    },
]
```
Multiple songs play simultaneously — add a voice intro with a delay, layer tracks, go wild.

A basic `startup_chime.wav` is included so it works out of the box.

### 4. Display
Customize quotes, logo, typing speed — make it yours.

## Files

| File | What it does |
|------|-------------|
| `Tony Stark.bat` | Double-click to launch (keeps terminal open) |
| `double_clap.py` | The script — all config at the top, engine at the bottom |
| `startup_chime.wav` | Default startup sound (generated, no copyright) |

## Suggested Songs

For the full Tony Stark experience, grab one of these from the Iron Man soundtracks:

| Song | Movie | Why |
|------|-------|-----|
| AC/DC - Back in Black | Iron Man 1 | *The* Tony Stark anthem |
| AC/DC - Shoot to Thrill | The Avengers | The suit-up landing scene |
| Black Sabbath - Iron Man | Iron Man 1 | End credits classic |
| AC/DC - Thunderstruck | Iron Man 2 | Expo entrance scene |
| AC/DC - Highway to Hell | Iron Man 2 | Monaco race scene |
| The Clash - Should I Stay or Should I Go | — | Not Iron Man, but it slaps |

Convert to `.wav`, drop in the folder, update the `SONGS` config, done.

## Requirements

- **Windows 10/11**
- **Python 3.10+**
- **A microphone**
- `pip install sounddevice numpy`

## Tips

- **Too sensitive?** Raise `CLAP_THRESHOLD` (try 0.15–0.20)
- **Can't trigger it?** Lower `CLAP_THRESHOLD` (try 0.08–0.10)
- **Want more time between claps?** Raise `DOUBLE_CLAP_WINDOW` (default 0.8s)
- **Add to startup**: Drop `Tony Stark.bat` in `shell:startup` to auto-launch on boot
- The script runs once per launch — clap, it opens everything, then closes

## License

MIT — do whatever you want with it.
