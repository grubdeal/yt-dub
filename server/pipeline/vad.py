"""Voice-activity-based chunker.

Takes a continuous stream of 16-bit PCM mono audio (16kHz) and splits it
into complete utterances: contiguous speech, bounded by a configurable
amount of trailing silence. This is what lets the pipeline process
"what was just said" as a unit, instead of fixed-size arbitrary slices
that might cut a word in half.
"""
import collections

import webrtcvad


class UtteranceChunker:
    def __init__(
        self,
        sample_rate: int = 16000,
        frame_ms: int = 30,
        vad_aggressiveness: int = 2,
        silence_ms_to_end: int = 500,
        min_utterance_ms: int = 400,
        max_utterance_ms: int = 12000,
        padding_ms: int = 200,
    ):
        self.sample_rate = sample_rate
        self.frame_bytes = int(sample_rate * frame_ms / 1000) * 2  # 16-bit samples
        self.vad = webrtcvad.Vad(vad_aggressiveness)
        self.silence_frames_to_end = max(1, silence_ms_to_end // frame_ms)
        self.min_utterance_bytes = int(sample_rate * min_utterance_ms / 1000) * 2
        self.max_utterance_bytes = int(sample_rate * max_utterance_ms / 1000) * 2

        pad_frames = max(1, padding_ms // frame_ms)
        self._pad_ring = collections.deque(maxlen=pad_frames)
        self._leftover = b""
        self._in_speech = False
        self._silence_run = 0
        self._current = bytearray()

    def add_pcm(self, chunk: bytes):
        """Feed raw PCM bytes. Returns a list of completed utterances (bytes)."""
        data = self._leftover + chunk
        n_frames = len(data) // self.frame_bytes
        usable = n_frames * self.frame_bytes
        self._leftover = data[usable:]
        out = []

        for i in range(0, usable, self.frame_bytes):
            frame = data[i : i + self.frame_bytes]
            is_speech = self.vad.is_speech(frame, self.sample_rate)

            if not self._in_speech:
                self._pad_ring.append(frame)
                if is_speech:
                    self._in_speech = True
                    self._silence_run = 0
                    self._current = bytearray()
                    for f in self._pad_ring:
                        self._current.extend(f)
                continue

            self._current.extend(frame)
            if is_speech:
                self._silence_run = 0
            else:
                self._silence_run += 1

            too_long = len(self._current) >= self.max_utterance_bytes
            ended = self._silence_run >= self.silence_frames_to_end or too_long
            if ended:
                if len(self._current) >= self.min_utterance_bytes:
                    out.append(bytes(self._current))
                self._current = bytearray()
                self._in_speech = False
                self._silence_run = 0
                self._pad_ring.clear()

        return out

    def flush(self):
        """Call on stream end to get whatever speech is left, if long enough."""
        if self._in_speech and len(self._current) >= self.min_utterance_bytes:
            result = bytes(self._current)
            self._current = bytearray()
            self._in_speech = False
            return result
        return None
