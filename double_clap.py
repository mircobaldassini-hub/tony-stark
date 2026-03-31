"""
Double-Clap Detector — Open your workspace with a clap!
=========================================================
Detects a double clap from your microphone and launches your
folders, programs, and browser sessions. Runs once per launch.

Requirements:  pip install sounddevice numpy
Usage:         python double_clap.py
               (or double-click "Tony Stark.bat")
"""

import subprocess, time, sys, threading, winsound, random
import os, tempfile, wave, struct, ctypes
import numpy as np
import sounddevice as sd


# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║                         CONFIGURATION                                      ║
# ║              Edit this section to customize your setup                      ║
# ╚══════════════════════════════════════════════════════════════════════════════╝

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


# ── 1. MICROPHONE SETTINGS ──────────────────────────────────────────────────
#    Adjust these if claps aren't detected or if it triggers too easily.
#    Tip: the volume monitor shows your mic levels in real-time — use it to
#    find the right threshold for your setup.

CLAP_THRESHOLD    = 0.12    # Volume to count as a clap (0.0–1.0). Lower = more sensitive
DOUBLE_CLAP_WINDOW = 0.8   # Max seconds between two claps to count as a double
MIN_GAP           = 0.12   # Min seconds between peaks (filters single-clap echoes)
SAMPLE_RATE       = 44100  # Audio sample rate (no need to change)
BLOCK_SIZE        = 1024   # Samples per block (~23ms, no need to change)


# ── 2. WHAT TO OPEN ─────────────────────────────────────────────────────────
#    Add/remove/edit actions. Three types available:
#
#    Folder:  {"type": "folder",  "path": r"C:\your\folder"}
#    Program: {"type": "program", "path": r"C:\path\to\app.exe"}
#    Chrome:  {"type": "chrome",  "urls": ["https://site1.com", "https://site2.com"]}

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

ACTIONS = [
    # -- Folders (opens in Windows Explorer) --
    {"type": "folder",  "path": os.path.expanduser("~\\Documents")},
    {"type": "folder",  "path": os.path.expanduser("~\\Desktop")},

    # -- Programs (uncomment and set your paths) --
    # {"type": "program", "path": r"C:\Program Files\YourApp\app.exe"},

    # -- Chrome windows (each entry opens a new window with those URLs) --
    {"type": "chrome",  "urls": ["https://github.com"]},
    # {"type": "chrome",  "urls": ["https://gmail.com", "https://calendar.google.com"]},
]


# ── 3. MUSIC ─────────────────────────────────────────────────────────────────
#    Songs to play on trigger. Place .wav files in the same folder as this script.
#    You can play multiple songs at the same time!
#
#    file:     filename (must be in the same folder as this script)
#    start:    start time in milliseconds
#    end:      end time in milliseconds
#    fade_out: fade out duration in ms (0 = no fade)
#    delay:    seconds to wait before playing this song (0 = immediate)

SONGS = [
    {
        "file": "startup_chime.wav",   # included — or replace with your own .wav!
        "start": 0,
        "end": 2200,
        "fade_out": 0,
        "delay": 0,
    },
    # Add more songs — they play simultaneously!
    # {
    #     "file": "your_song.wav",
    #     "start": 5000,
    #     "end": 30000,
    #     "fade_out": 2000,
    #     "delay": 0,
    # },
]


# ── 4. DISPLAY ───────────────────────────────────────────────────────────────
#    Customize the logo, title, and random quotes shown on trigger.

TITLE = "DOUBLE CLAP DETECTOR"

QUOTES = [
    "Back to the lab.",
    "Let's cook.",
    "Time to make some money.",
]

LOGO = """
    ████████  ██████  ███   ██ ██   ██    ███████ ████████  █████  ██████  ██  ██
       ██    ██    ██ ████  ██  ██ ██     ██         ██    ██   ██ ██   ██ ██ ██
       ██    ██    ██ ██ ██ ██   ████     ███████    ██    ███████ ██████  █████
       ██    ██    ██ ██  ████    ██           ██    ██    ██   ██ ██   ██ ██ ██
       ██     ██████  ██   ███    ██      ███████    ██    ██   ██ ██   ██ ██  ██

                         I  N  D  U  S  T  R  I  E  S

{quote}

    ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

TYPING_SPEED   = 0.02   # Seconds per character for the typing effect
LOADING_SPEED  = 1.2    # Seconds for the loading bar animation


# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║                    ENGINE — No need to edit below this line                ║
# ╚══════════════════════════════════════════════════════════════════════════════╝

executed = False
last_clap_time = 0.0
clap_count = 0
lock = threading.Lock()


# ── Audio helpers ────────────────────────────────────────────────────────────

def prepare_clip(song):
    """Slice a .wav file and apply fade out. Returns path to temp file."""
    try:
        filepath = os.path.join(SCRIPT_DIR, song["file"])
        with wave.open(filepath, "rb") as wf:
            sr = wf.getframerate()
            nch = wf.getnchannels()
            sw = wf.getsampwidth()

            start_frame = int(sr * song["start"] / 1000)
            end_frame = int(sr * song["end"] / 1000)
            wf.setpos(start_frame)
            raw = wf.readframes(end_frame - start_frame)

        if sw == 2:
            dtype = np.int16
        elif sw == 3:
            raw_bytes = bytearray(raw)
            samples = []
            for i in range(0, len(raw_bytes), 3):
                b = raw_bytes[i:i+3]
                val = int.from_bytes(b, byteorder="little", signed=True)
                samples.append(val >> 8)
            data = np.array(samples, dtype=np.int16)
            sw = 2
            raw = None
        elif sw == 4:
            dtype = np.int32

        if raw is not None:
            data = np.frombuffer(raw, dtype=dtype).copy()

        fade_samples = int(sr * nch * song["fade_out"] / 1000)
        if fade_samples > 0 and fade_samples <= len(data):
            fade = np.linspace(1.0, 0.0, fade_samples)
            data[-fade_samples:] = (data[-fade_samples:].astype(np.float64) * fade).astype(data.dtype)

        tmp = os.path.join(tempfile.gettempdir(), f"clap_clip_{id(song)}.wav")
        with wave.open(tmp, "wb") as out:
            out.setnchannels(nch)
            out.setsampwidth(sw)
            out.setframerate(sr)
            out.writeframes(data.tobytes())

        return tmp
    except Exception as e:
        print(f"  ❌  Audio error: {e}")
        return None


def _play_wav(path):
    """Play a wav in a subprocess (allows multiple simultaneous sounds)."""
    subprocess.Popen([
        sys.executable, "-c",
        f'import winsound; winsound.PlaySound(r"{path}", winsound.SND_FILENAME)'
    ])


def play_songs():
    """Prepare and launch all songs with their delays."""
    clips = []
    for song in SONGS:
        tmp = prepare_clip(song)
        if tmp:
            clips.append((tmp, song.get("delay", 0)))

    for tmp, delay in clips:
        if delay > 0:
            time.sleep(delay)
        _play_wav(tmp)


# ── Visual effects ───────────────────────────────────────────────────────────

def typewrite(text, delay=None):
    """Typing effect — prints one char at a time."""
    if delay is None:
        delay = TYPING_SPEED
    for ch in text:
        sys.stdout.write(ch)
        sys.stdout.flush()
        time.sleep(delay)
    print()


def loading_bar(label, duration=None, width=30):
    """Animated loading bar."""
    if duration is None:
        duration = LOADING_SPEED
    for i in range(width + 1):
        filled = "█" * i
        empty = "░" * (width - i)
        pct = int(i / width * 100)
        sys.stdout.write(f"\r  {label} [{filled}{empty}] {pct}%")
        sys.stdout.flush()
        time.sleep(duration / width)
    print(" ✓")


# ── Main trigger sequence ────────────────────────────────────────────────────

def execute_actions():
    """The full launch sequence: clear screen, show logo, play music, open everything."""
    global executed
    executed = True

    os.system("cls")

    hwnd = ctypes.windll.kernel32.GetConsoleWindow()

    # Logo + quote
    quote = f'"{random.choice(QUOTES)}"'
    print(LOGO.format(quote=quote.center(78)))
    time.sleep(0.5)

    # Typing effect
    typewrite("  J.A.R.V.I.S. ONLINE — Initializing workspace...")
    print()

    # Music
    play_songs()
    time.sleep(0.3)

    # System loading bar
    loading_bar("SYSTEM")
    print()

    # Open actions one by one
    icons = {"folder": "📂", "program": "🚀", "chrome": "🌐"}
    for action in ACTIONS:
        try:
            icon = icons.get(action["type"], "▶")
            if action["type"] == "folder":
                name = action["path"].split("\\")[-1]
                typewrite(f"  {icon}  Opening folder: {name}")
                subprocess.Popen(["explorer", action["path"]])

            elif action["type"] == "program":
                name = os.path.basename(action["path"]).replace(".exe", "")
                typewrite(f"  {icon}  Launching: {name}")
                subprocess.Popen([action["path"]])

            elif action["type"] == "chrome":
                urls = action["urls"]
                typewrite(f"  {icon}  Chrome → {', '.join(urls)}")
                subprocess.Popen([CHROME, "--new-window"] + urls)

        except FileNotFoundError:
            print(f"  ❌  Not found: {action.get('path', action.get('urls'))}")
        except Exception as e:
            print(f"  ❌  Error: {e}")

        time.sleep(0.6)
        ctypes.windll.user32.SetForegroundWindow(hwnd)

    # Completion
    print()
    loading_bar("COMPLETE", duration=0.8)
    typewrite("\n  ✅  All systems online.")

    longest = max((s["end"] - s["start"]) for s in SONGS) / 1000
    time.sleep(longest)
    os._exit(0)


# ── Clap detection ───────────────────────────────────────────────────────────

def audio_callback(indata, frames, time_info, status):
    """Called for each audio block from the microphone."""
    global last_clap_time, clap_count, executed

    if executed:
        return

    volume = np.sqrt(np.mean(indata ** 2))

    if volume > 0.01:
        bar = "█" * int(volume * 100)
        print(f"  🔊 vol: {volume:.4f}  {bar}", end="\r")

    if volume < CLAP_THRESHOLD:
        return

    now = time.time()

    with lock:
        gap = now - last_clap_time

        if gap < MIN_GAP:
            return

        if gap > DOUBLE_CLAP_WINDOW:
            clap_count = 1
            last_clap_time = now
            print(f"  👏  First clap detected (vol: {volume:.3f})")
            return

        clap_count += 1
        if clap_count >= 2:
            clap_count = 0
            last_clap_time = 0
            print(f"  👏👏 Second clap! (vol: {volume:.3f})")
            threading.Thread(target=execute_actions, daemon=True).start()


# ── Entry point ──────────────────────────────────────────────────────────────

def main():
    print("=" * 55)
    print(f"  🎤  {TITLE}")
    print("=" * 55)
    print(f"  Volume threshold: {CLAP_THRESHOLD}")
    print(f"  Window:           {DOUBLE_CLAP_WINDOW}s")
    print(f"  Min gap:          {MIN_GAP}s")
    print()

    default_input = sd.query_devices(kind='input')
    print(f"  Microphone: {default_input['name']}")
    print()
    print("  Listening... double clap to start! 👏👏")
    print("  (Ctrl+C to exit)")
    print()

    try:
        with sd.InputStream(
            samplerate=SAMPLE_RATE,
            blocksize=BLOCK_SIZE,
            channels=1,
            callback=audio_callback,
        ):
            while True:
                time.sleep(0.1)
    except KeyboardInterrupt:
        print("\n👋  Closed!")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌  Audio error: {e}")
        print("   Check that your microphone is connected and working.")
        sys.exit(1)


if __name__ == "__main__":
    main()
