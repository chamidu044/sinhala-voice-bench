"""Audio helpers: load, resample, make a telephone-quality copy, cut into frames."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import soundfile as sf
import soxr


def load_mono(path: str | Path, target_rate: int | None = None) -> tuple[np.ndarray, int]:
    """Load a file as mono float32. Optionally resample to target_rate."""
    data, rate = sf.read(str(path), dtype="float32", always_2d=True)
    mono = data.mean(axis=1)
    if target_rate and target_rate != rate:
        mono = soxr.resample(mono, rate, target_rate).astype(np.float32)
        rate = target_rate
    return mono, rate


def to_int16(x: np.ndarray) -> np.ndarray:
    return (np.clip(x, -1.0, 1.0) * 32767).astype(np.int16)


# --- Telephone simulation ----------------------------------------------------
# Real calls (like the ones CXCaller handles) arrive as 8 kHz G.711 mu-law audio.
# That throws away everything above ~3.4 kHz and adds quantisation noise, which
# hurts speech-to-text. We simulate it so the benchmark can report both
# "clean" (16 kHz) and "phone line" (8 kHz) numbers.

_MU = 255.0


def mulaw_roundtrip(x: np.ndarray) -> np.ndarray:
    """Encode to 8-bit mu-law and decode back, keeping float32 output."""
    x = np.clip(x, -1.0, 1.0)
    encoded = np.sign(x) * np.log1p(_MU * np.abs(x)) / np.log1p(_MU)
    quantised = np.round((encoded + 1) / 2 * 255) / 255 * 2 - 1
    decoded = np.sign(quantised) * (np.expm1(np.abs(quantised) * np.log1p(_MU)) / _MU)
    return decoded.astype(np.float32)


def telephone_copy(x: np.ndarray, rate: int) -> tuple[np.ndarray, int]:
    """Downsample to 8 kHz and apply mu-law companding."""
    narrow = soxr.resample(x, rate, 8000).astype(np.float32) if rate != 8000 else x
    return mulaw_roundtrip(narrow), 8000


def frames(x_int16: np.ndarray, rate: int, frame_ms: int = 20):
    """Yield consecutive int16 chunks of frame_ms (the last one zero-padded)."""
    hop = rate * frame_ms // 1000
    for start in range(0, len(x_int16), hop):
        chunk = x_int16[start : start + hop]
        if len(chunk) < hop:
            chunk = np.pad(chunk, (0, hop - len(chunk)))
        yield chunk
