"""yt-dub local server.

Talks to the browser extension over a WebSocket. For every connection:

  1. The FIRST message must be JSON: {"type": "config", "target_lang": "...",
     "consent": "I OWN THIS VOICE OR HAVE PERMISSION"}. Anything else and the
     connection is closed immediately — no audio is ever processed without
     this exact confirmation, regardless of what the extension already
     checked on its side.
  2. After that, binary frames are raw 16-bit PCM mono audio at the rate
     given in config (the extension sends 16kHz).
  3. The first several seconds of speech are kept aside as a voice
     reference, not dubbed. Once there's enough reference audio, each
     subsequent utterance is transcribed, translated, and re-spoken in the
     cloned voice, and sent back as a binary WAV frame.

Run with:  uvicorn app:app --host 127.0.0.1 --port 8765
"""
import asyncio
import json
import logging
from concurrent.futures import ThreadPoolExecutor

from fastapi import FastAPI, WebSocket, WebSocketDisconnect

from pipeline.vad import UtteranceChunker
from pipeline.tts import SpeakerReference, synthesize
from pipeline.asr import transcribe
from pipeline.translate import translate
from pipeline.lang_lock import LanguageLock

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("yt-dub")

REQUIRED_CONSENT = "I OWN THIS VOICE OR HAVE PERMISSION"

app = FastAPI()
_executor = ThreadPoolExecutor(max_workers=2)


async def run_blocking(fn, *args):
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(_executor, fn, *args)


@app.websocket("/dub")
async def dub(ws: WebSocket):
    await ws.accept()

    try:
        first = await ws.receive_text()
    except WebSocketDisconnect:
        return

    try:
        config = json.loads(first)
    except (json.JSONDecodeError, TypeError):
        await ws.close(code=4000)
        return

    if config.get("type") != "config" or config.get("consent") != REQUIRED_CONSENT:
        await ws.send_text(json.dumps({"type": "error", "message": "consent phrase missing or incorrect"}))
        await ws.close(code=4001)
        return

    target_lang = config.get("target_lang", "en")
    sample_rate = int(config.get("sample_rate", 16000))

    chunker = UtteranceChunker(sample_rate=sample_rate)
    speaker_ref = SpeakerReference(sample_rate=sample_rate)
    lang_lock = LanguageLock()
    await ws.send_text(json.dumps({"type": "status", "message": "listening, building voice reference..."}))

    try:
        while True:
            msg = await ws.receive()
            if msg.get("type") == "websocket.disconnect":
                break
            pcm = msg.get("bytes")
            if pcm is None:
                continue

            if not speaker_ref.ready:
                just_ready = speaker_ref.add(pcm)
                if just_ready:
                    await ws.send_text(json.dumps({"type": "status", "message": "voice reference ready, dubbing will start now"}))
                # also still feed the chunker so the reference utterance
                # itself isn't lost from the speech/silence tracking
                chunker.add_pcm(pcm)
                continue

            utterances = chunker.add_pcm(pcm)
            for utt in utterances:
                await handle_utterance(ws, utt, sample_rate, target_lang, speaker_ref.path, lang_lock)

    except WebSocketDisconnect:
        pass
    finally:
        speaker_ref.cleanup()


async def handle_utterance(
    ws: WebSocket,
    pcm: bytes,
    sample_rate: int,
    target_lang: str,
    speaker_wav: str,
    lang_lock: LanguageLock,
):
    try:
        was_unlocked = lang_lock.locked is None
        text, src_lang, prob = await run_blocking(transcribe, pcm, sample_rate, lang_lock.locked)
        if not text:
            return

        if was_unlocked:
            now_locked = lang_lock.observe(src_lang, prob)
            if now_locked:
                await ws.send_text(json.dumps({
                    "type": "status",
                    "message": f"source language locked to '{now_locked}'",
                }))

        translated = await run_blocking(translate, text, src_lang, target_lang)
        wav_bytes = await run_blocking(synthesize, translated, speaker_wav, target_lang)
        await ws.send_bytes(wav_bytes)
    except Exception as e:
        log.exception("utterance pipeline failed")
        await ws.send_text(json.dumps({"type": "error", "message": str(e)}))
