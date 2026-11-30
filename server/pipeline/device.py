"""Picks the right compute device per platform.

- Linux / Windows with an NVIDIA GPU: CUDA everywhere.
- Apple Silicon (M1/M2/M3...): PyTorch models (the TTS step) can use MPS
  (Metal), but faster-whisper's backend (ctranslate2) has no MPS support
  at all — only CPU or CUDA — so ASR always runs on CPU there.
- Everything else (Intel Mac, no GPU, etc.): CPU.
"""


def get_torch_device() -> str:
    """Device string for PyTorch-based models (TTS)."""
    import torch

    if torch.cuda.is_available():
        return "cuda"
    if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
        return "mps"
    return "cpu"


def get_whisper_device() -> str:
    """Device string for faster-whisper (ctranslate2 backend: cpu or cuda only)."""
    import torch

    return "cuda" if torch.cuda.is_available() else "cpu"


def get_whisper_compute_type(device: str) -> str:
    # float16 needs a real GPU; int8 is the recommended CPU-friendly default
    # (faster and lighter than float32 with only a small accuracy cost).
    return "float16" if device == "cuda" else "int8"
