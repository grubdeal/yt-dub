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

## Setup

### Server

Requires Python 3.10+. The extension works identically on Linux, macOS and
Windows (it's just a Chrome extension); the server runs everywhere Python
and PyTorch do, but hardware acceleration differs by platform:

| Platform | ASR (faster-whisper) | TTS (voice cloning) |
|---|---|---|
| Linux / Windows + NVIDIA GPU | CUDA — fast | CUDA — fast |
| Apple Silicon (M1/M2/M3...) | **CPU only** — ctranslate2 (faster-whisper's backend) has no Metal/MPS support | MPS (Metal) — reasonably fast |
| Intel Mac, or no GPU at all | CPU | CPU |

Device selection is automatic (`pipeline/device.py`) — nothing to
configure. On CPU-only setups, or Apple Silicon's CPU-bound ASR step,
expect the pipeline to fall further behind live playback than on a CUDA
GPU; it'll still work, just with more lag per sentence.

```bash
cd server
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

First run will download the XTTS-v2 and faster-whisper model weights
(several GB total) — make sure you have network access and disk space.

Install at least one argostranslate language pair before first use, e.g.
from a Python shell:

```python
from pipeline.translate import ensure_language_pair
ensure_language_pair("en", "ru")  # source -> target, repeat as needed
```

Run the server:

```bash
uvicorn app:app --host 127.0.0.1 --port 8765
```

### Browser extension

1. Go to `chrome://extensions`, enable **Developer mode**.
2. **Load unpacked** → select the `extension/` folder.
3. Open a YouTube video, click the extension icon.
4. Pick a target language, type the exact confirmation phrase shown in the
   popup, and click **Start dubbing**.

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
