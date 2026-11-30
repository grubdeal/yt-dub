"""Speech recognition wrapper around faster-whisper.

Lazily loads the model on first use so the server starts instantly and
only pays the (large) load cost once dubbing actually begins.
"""
import numpy as np

_model = None


def _get_model():
    global _model
    if _model is None:
        from faster_whisper import WhisperModel

        # "small" is a reasonable latency/quality tradeoff for near-real-time
        # use; switch to "medium"/"large-v3" for better accuracy if you have
        # the GPU headroom and can tolerate more lag.
        _model = WhisperModel("small", device="auto", compute_type="auto")
    return _model


def pcm16_to_float32(pcm_bytes: bytes) -> np.ndarray:
    audio = np.frombuffer(pcm_bytes, dtype=np.int16).astype(np.float32)
    return audio / 32768.0


def transcribe(pcm_bytes: bytes, sample_rate: int = 16000):
    """Returns (text, detected_language) for one utterance of 16kHz mono PCM16."""
    audio = pcm16_to_float32(pcm_bytes)
    model = _get_model()
    segments, info = model.transcribe(audio, beam_size=1, vad_filter=False)
    text = " ".join(seg.text.strip() for seg in segments).strip()
    return text, info.language
