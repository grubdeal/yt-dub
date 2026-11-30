# yt-dub

Near-real-time dubbing of a YouTube tab into another language, spoken in a
**cloned voice of the person actually talking** in the video.

> ⚠️ **Read this before anything else.**
>
> Cloning someone's voice without their permission is a real harm — it lets
> you generate audio of a real, identifiable person "saying" things they
> never said, even if the words are a faithful translation. This tool is
> for **your own content**, or content where **you have the speaker's
> explicit permission** to clone their voice (e.g. a co-creator, a client
> who hired you to dub their video, your own recorded lectures). It is
> **not** for dubbing random creators' YouTube videos without asking them.
>
> Both the browser extension and the local server require you to type an
> exact confirmation phrase before any audio is processed — on purpose, so
> this can't be used on autopilot against content you don't have the right
> to clone.

## What it actually does, honestly

- "Real-time" here means **near-real-time with a lag of several seconds
  per spoken sentence** (speech recognition + translation + voice-cloned
  synthesis all take time). It is not instant, the same way a human
  simultaneous interpreter isn't instant.
- It dubs **speech only**. Background music/effects in the original audio
  are not currently preserved (see Roadmap).
- Voice cloning quality depends entirely on how much clean reference audio
  of the speaker it gets at the start (first ~6 seconds of detected
  speech) and on your hardware. On CPU-only machines, expect it to be too
  slow to keep up in practice — a GPU is strongly recommended.
- This is a personal-use local tool: the server runs on your own machine,
  not as a public service.

## How it works

```
YouTube tab audio
   │  (chrome.tabCapture, in an offscreen document)
   ▼
Browser extension ──WebSocket (raw 16kHz PCM)──▶ Local Python server
                                                      │
                                       VAD chunks speech into utterances
                                                      │
                                     faster-whisper transcribes (+ detects language)
                                                      │
                                          argostranslate translates text
                                                      │
                                   Coqui XTTS-v2 re-speaks it in the cloned voice
                                                      │
Browser extension ◀──WebSocket (WAV bytes)─────────────┘
   │
Plays the dubbed audio; original tab audio is muted
```

The **first several seconds** of detected speech are kept aside as the
voice-cloning reference and are not dubbed themselves — the tool needs a
clean sample of the real voice before it can clone it.

## Installation

### What you need first

| Component | Version | Why |
|---|---|---|
| Git | any recent version | to clone this repository |
| Python | **3.10 or newer** | the server is written in it |
| Google Chrome (or any Chromium browser) | recent | runs the extension |
| NVIDIA GPU + CUDA (Linux/Windows) or Apple Silicon Mac | optional, strongly recommended | see the performance table below |

Hardware acceleration differs by platform — the extension itself is
identical everywhere, only the server's speed changes:

| Platform | ASR (faster-whisper) | TTS (voice cloning) |
|---|---|---|
| Linux / Windows + NVIDIA GPU | CUDA — fast | CUDA — fast |
| Apple Silicon (M1/M2/M3...) | **CPU only** — ctranslate2 (faster-whisper's backend) has no Metal/MPS support | MPS (Metal) — reasonably fast |
| Intel Mac, or no GPU at all | CPU — slow | CPU — slow |

Device selection is automatic (`server/pipeline/device.py`) — nothing to
configure yourself.

---

### Windows

1. Install Git: **https://git-scm.com/downloads** (default options are fine).
2. Install Python 3.10+: **https://www.python.org/downloads/** — on the
   first installer screen, check **"Add python.exe to PATH"**.
3. Open **PowerShell**: `Win + R` → type `powershell` → Enter.
4. Clone the repository and go into the server folder:
   ```powershell
   git clone https://github.com/grubdeal/yt-dub.git
   cd yt-dub\server
   ```
5. Create and activate a virtual environment:
   ```powershell
   python -m venv .venv
   .venv\Scripts\activate
   ```
6. Install the dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
7. Install at least one translation language pair (source → target you
   plan to use):
   ```powershell
   python -c "from pipeline.translate import ensure_language_pair; ensure_language_pair('en', 'ru')"
   ```
8. Start the server (first run also downloads the XTTS-v2 and
   faster-whisper model weights — several GB, needs network + disk space):
   ```powershell
   uvicorn app:app --host 127.0.0.1 --port 8765
   ```

### macOS

1. Install Git — usually ships with the Xcode Command Line Tools:
   ```bash
   xcode-select --install
   ```
   or via [Homebrew](https://brew.sh/): `brew install git`
2. Install Python 3.10+:
   ```bash
   brew install python3
   ```
   (or an installer from **https://www.python.org/downloads/macos/**)
3. Open **Terminal** (Cmd + Space → "Terminal").
4. Clone the repository and go into the server folder:
   ```bash
   git clone https://github.com/grubdeal/yt-dub.git
   cd yt-dub/server
   ```
5. Create and activate a virtual environment:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```
6. Install the dependencies:
   ```bash
   pip install -r requirements.txt
   ```
7. Install at least one translation language pair:
   ```bash
   python3 -c "from pipeline.translate import ensure_language_pair; ensure_language_pair('en', 'ru')"
   ```
8. Start the server (first run also downloads the XTTS-v2 and
   faster-whisper model weights — several GB, needs network + disk space):
   ```bash
   uvicorn app:app --host 127.0.0.1 --port 8765
   ```

### Linux

1. Install Git and Python 3.10+ if you don't already have them:
   - Debian/Ubuntu: `sudo apt update && sudo apt install git python3 python3-venv python3-pip`
   - Fedora: `sudo dnf install git python3 python3-pip`
   - Arch: `sudo pacman -S git python python-pip`
2. Clone the repository and go into the server folder:
   ```bash
   git clone https://github.com/grubdeal/yt-dub.git
   cd yt-dub/server
   ```
3. Create and activate a virtual environment:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```
4. Install the dependencies:
   ```bash
   pip install -r requirements.txt
   ```
5. Install at least one translation language pair:
   ```bash
   python3 -c "from pipeline.translate import ensure_language_pair; ensure_language_pair('en', 'ru')"
   ```
6. Start the server (first run also downloads the XTTS-v2 and
   faster-whisper model weights — several GB, needs network + disk space):
   ```bash
   uvicorn app:app --host 127.0.0.1 --port 8765
   ```

Leave this terminal window open and running — the server needs to stay
up for the extension to talk to it. To stop it later, `Ctrl+C` in that
window.

---

### Load the browser extension

Run the helper script for your OS from inside the `extension/` folder —
it opens `chrome://extensions` for you and copies the folder path to your
clipboard:

```bash
# macOS / Linux
cd extension
./install.sh
```

```powershell
# Windows (PowerShell)
cd extension
.\install.ps1
```

> The script stops exactly where Chrome requires a real click from you —
> enabling Developer mode and choosing "Load unpacked" can't be (and
> shouldn't be) automated by any script; that's Chrome's own security
> boundary, not a limitation of this tool.

Then, by hand:

1. In the `chrome://extensions` tab that just opened, turn on
   **Developer mode** (top-right toggle).
2. Click **Load unpacked**, and paste in the folder path (already on
   your clipboard if the script managed to copy it).
3. Open a YouTube video in another tab.
4. Open the popup either by clicking the yt-dub icon in Chrome's
   toolbar, or with the keyboard shortcut **Ctrl+Shift+Y**
   (**Cmd+Shift+Y** on macOS) — changeable at `chrome://extensions/shortcuts`.
5. Pick a **target language**, type the exact confirmation phrase shown
   in the popup, then click **Start dubbing**.

Make sure the server from the steps above is still running in its
terminal — the extension connects to it at `ws://localhost:8765/dub` by
default (editable in the popup if you changed the port).

## Limitations / honesty section

- No background-music preservation yet — dubbed speech currently replaces
  the entire tab audio rather than just the vocal track.
- Latency is per-utterance, not streaming-smooth: you'll hear a pause
  after each sentence while it's processed.
- Multi-speaker videos: the tool clones whichever voice it captured first
  as the reference and will (incorrectly) apply that same cloned voice to
  everyone speaking — it does not currently do speaker diarization.
- This is a local personal-use tool. It has no built-in way to verify that
  your typed consent is actually true — that responsibility is entirely
  yours, same as with any other recording/editing software.

## Roadmap ideas

- Vocal/background separation (Demucs) so music and sound effects survive
  the dub.
- Speaker diarization for multi-speaker videos, with a separate cloned
  voice (and separate consent) per speaker.
- Streaming XTTS synthesis instead of per-utterance, to cut perceived
  latency.
- A "preview reference clip" step in the popup so you can hear what voice
  is about to be cloned before committing to a full run.
