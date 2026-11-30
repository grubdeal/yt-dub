"""Locks the detected source language in place after enough confidence has
built up, instead of re-running language detection on every utterance.

Why: a single short or noisy utterance can make Whisper's language
detector flicker (e.g. a one-word reaction gets misread as a different
language), which would otherwise make the translation target jump around
mid-video. Once we're confident enough, we freeze it and force all later
transcriptions to decode in that language — which is also faster, since
Whisper skips its language-ID pass entirely.
"""


class LanguageLock:
    def __init__(self, min_confidence: float = 0.9, cumulative_threshold: float = 1.2):
        self.min_confidence = min_confidence
        self.cumulative_threshold = cumulative_threshold
        self._scores = {}
        self.locked = None

    def observe(self, lang: str, prob: float) -> str:
        """Feed one utterance's (language, confidence). Returns the locked
        language once decided, or None while still undecided."""
        if self.locked is not None:
            return self.locked
        if prob >= self.min_confidence:
            self.locked = lang
            return self.locked
        self._scores[lang] = self._scores.get(lang, 0.0) + prob
        if self._scores[lang] >= self.cumulative_threshold:
            self.locked = lang
        return self.locked
