"""Voice-cloning TTS via Coqui XTTS-v2.

Everything here only runs once you've already (a) gotten a real consent
confirmation from the client and (b) collected a reference clip of the
speaker's own voice — see SpeakerReference below and the consent gate in
server/app.py. This module does not and should not decide consent itself.
"""
import io
import os
import tempfile

import numpy as np
import soundfile as sf

_model = None


def _get_model():
    global _model
    if _model is None:
        from TTS.api import TTS

        from .device import get_torch_device

        _model = TTS("tts_models/multilingual/multi-dataset/xtts_v2")
        _model.to(get_torch_device())  # cuda / mps (Apple Silicon) / cpu
    return _model


def pcm16_bytes_to_wav_file(pcm_bytes: bytes, sample_rate: int, path: str):
    audio = np.frombuffer(pcm_bytes, dtype=np.int16).astype(np.float32) / 32768.0
    sf.write(path, audio, sample_rate, subtype="PCM_16")


def synthesize(text: str, speaker_wav_path: str, language: str) -> bytes:
    """Returns a WAV file's bytes for `text`, spoken in the cloned voice."""
    model = _get_model()
    wav = model.tts(text=text, speaker_wav=speaker_wav_path, language=language)
    buf = io.BytesIO()
    sf.write(buf, np.array(wav, dtype=np.float32), model.synthesizer.output_sample_rate, format="WAV")
    return buf.getvalue()


class SpeakerReference:
    """Accumulates incoming PCM until there's enough clean audio to use as
    an XTTS voice-cloning reference, then writes it once to a temp file."""

    def __init__(self, sample_rate: int, min_seconds: float = 6.0):
        self.sample_rate = sample_rate
        self.min_bytes = int(sample_rate * min_seconds) * 2
        self._buf = bytearray()
        self.path = None

    @property
    def ready(self) -> bool:
        return self.path is not None

    def add(self, pcm_bytes: bytes) -> bool:
        """Feed more reference audio. Returns True once a reference file has
        just been finalized (call only until this returns True)."""
        if self.ready:
            return True
        self._buf.extend(pcm_bytes)
        if len(self._buf) >= self.min_bytes:
            fd, path = tempfile.mkstemp(suffix=".wav", prefix="ytdub_speaker_")
            os.close(fd)
            pcm16_bytes_to_wav_file(bytes(self._buf), self.sample_rate, path)
            self.path = path
            return True
        return False

    def cleanup(self):
        if self.path and os.path.exists(self.path):
            os.remove(self.path)
