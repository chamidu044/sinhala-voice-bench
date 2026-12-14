"""Find when the agent starts talking, from audio the caller actually received.

We do not trust the agent's own timers for the headline number. A recent study
(Spanish phone calls, Pipecat and LiveKit) found frameworks' self-reported
latency was 9% to 22% lower than what a caller actually waits. So the caller bot
records what it hears, and this module finds the first moment the reply becomes
audible.

How: split the received audio into short frames (10 ms), compute each frame's
loudness in dBFS, and return the first time loudness stays above a threshold
for a minimum duration. The minimum duration stops a single click or packet of
noise from counting as speech.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

DEFAULT_THRESHOLD_DBFS = -45.0
DEFAULT_MIN_SPEECH_MS = 60
FRAME_MS = 10


def frame_dbfs(samples: np.ndarray, sample_rate: int, frame_ms: int = FRAME_MS) -> np.ndarray:
    """Loudness per frame in dBFS. Input is mono float32 in [-1, 1] or int16."""
    x = samples.astype(np.float32)
    if samples.dtype == np.int16:
        x = x / 32768.0
    hop = max(1, sample_rate * frame_ms // 1000)
    n = len(x) // hop
    if n == 0:
        return np.array([], dtype=np.float32)
    frames = x[: n * hop].reshape(n, hop)
    rms = np.sqrt(np.mean(frames**2, axis=1) + 1e-12)
    return 20 * np.log10(rms)


def first_onset(
    levels_db: Sequence[float],
    *,
    start_index: int = 0,
    threshold_dbfs: float = DEFAULT_THRESHOLD_DBFS,
    min_frames: int = DEFAULT_MIN_SPEECH_MS // FRAME_MS,
) -> int | None:
    """Index of the first frame (at or after start_index) that begins a loud run of min_frames."""
    run = 0
    for i in range(start_index, len(levels_db)):
        if levels_db[i] > threshold_dbfs:
            run += 1
            if run >= min_frames:
                return i - min_frames + 1
        else:
            run = 0
    return None


def speech_end_s(
    samples: np.ndarray,
    sample_rate: int,
    *,
    floor_dbfs: float = -50.0,
    min_run_ms: int = 150,
    max_gap_ms: int = 50,
) -> float:
    """Seconds from the start of a clip to the end of its speech.

    Recordings usually have some silence after the last word. Latency must be
    counted from the end of the words, not the end of the file, otherwise every
    agent looks faster than it is. The threshold follows the clip's own peak
    (30 dB below it), so quiet and loud recordings are treated alike.

    A click, a breath or a mouse tap after the last word is loud but short, so
    only stretches of sound at least ``min_run_ms`` long count as speech. Small
    dips inside a word (up to ``max_gap_ms``) do not break a stretch.
    """
    levels = frame_dbfs(samples, sample_rate)
    if len(levels) == 0:
        return 0.0
    threshold = max(float(levels.max()) - 30.0, floor_dbfs)
    loud = np.nonzero(levels > threshold)[0]
    if len(loud) == 0:
        return len(samples) / sample_rate
    max_gap = max_gap_ms // FRAME_MS + 1
    min_run = max(1, min_run_ms // FRAME_MS)
    # Group loud frames into stretches, allowing short gaps inside a stretch.
    runs: list[tuple[int, int]] = []
    run_start = prev = int(loud[0])
    for i in map(int, loud[1:]):
        if i - prev > max_gap:
            runs.append((run_start, prev))
            run_start = i
        prev = i
    runs.append((run_start, prev))
    speech = [r for r in runs if r[1] - r[0] + 1 >= min_run]
    last = speech[-1][1] if speech else runs[-1][1]
    return (last + 1) * FRAME_MS / 1000


@dataclass
class TimedLevels:
    """Loudness per received frame together with the wall-clock time the frame arrived.

    Frames from WebRTC arrive in bursts, so we keep the real arrival time of
    each one instead of assuming they are perfectly evenly spaced.
    """

    arrival_s: list[float]
    level_db: list[float]

    def onset_after(
        self,
        t0: float,
        *,
        threshold_dbfs: float = DEFAULT_THRESHOLD_DBFS,
        min_frames: int = DEFAULT_MIN_SPEECH_MS // FRAME_MS,
        frame_s: float = FRAME_MS / 1000,
    ) -> float | None:
        """Time (same clock as t0) when audible speech starts after t0, or None.

        A frame's arrival time is when its last sample arrived, so the speech
        actually started one frame earlier; we subtract that.
        """
        start = next((i for i, t in enumerate(self.arrival_s) if t >= t0), None)
        if start is None:
            return None
        i = first_onset(
            self.level_db, start_index=start, threshold_dbfs=threshold_dbfs, min_frames=min_frames
        )
        if i is None:
            return None
        return self.arrival_s[i] - frame_s
