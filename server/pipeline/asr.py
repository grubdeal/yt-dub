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

        from .device import get_whisper_device, get_whisper_compute_type

        device = get_whisper_device()
        compute_type = get_whisper_compute_type(device)
        # "small" is a reasonable latency/quality tradeoff for near-real-time
        # use; switch to "medium"/"large-v3" for better accuracy if you have
        # the GPU headroom and can tolerate more lag. Note: on Apple
        # Silicon this always runs on CPU (ctranslate2 has no MPS support).
        _model = WhisperModel("small", device=device, compute_type=compute_type)
    return _model


def pcm16_to_float32(pcm_bytes: bytes) -> np.ndarray:
    audio = np.frombuffer(pcm_bytes, dtype=np.int16).astype(np.float32)
    return audio / 32768.0


def transcribe(pcm_bytes: bytes, sample_rate: int = 16000, language: str = None):
    """Returns (text, language, language_probability) for one utterance of
    16kHz mono PCM16.

    Pass `language=None` to let Whisper auto-detect (returns its confidence
    in language_probability). Pass an explicit language code to skip
    detection entirely and force decoding in that language — faster, and
    avoids a short/ambiguous utterance flipping the detected language.
    """
    audio = pcm16_to_float32(pcm_bytes)
    model = _get_model()
    segments, info = model.transcribe(audio, beam_size=1, vad_filter=False, language=language)
    text = " ".join(seg.text.strip() for seg in segments).strip()
    lang = language if language is not None else info.language
    prob = 1.0 if language is not None else info.language_probability
    return text, lang, prob
