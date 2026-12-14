import numpy as np
import pytest

from svbench.metrics.latency import TimedLevels, first_onset, frame_dbfs, speech_end_s

RATE = 16000


def tone(seconds, amp=0.3):
    t = np.arange(int(RATE * seconds)) / RATE
    return (amp * np.sin(2 * np.pi * 300 * t)).astype(np.float32)


def silence(seconds):
    return np.zeros(int(RATE * seconds), dtype=np.float32)


def test_frame_dbfs_levels():
    levels = frame_dbfs(np.concatenate([silence(0.1), tone(0.1)]), RATE)
    assert len(levels) == 20
    assert levels[:10].max() < -100
    assert levels[10:].min() > -15


def test_first_onset_ignores_short_clicks():
    levels = [-90] * 10 + [-20] + [-90] * 10 + [-20] * 10
    assert first_onset(levels, min_frames=6) == 21


def test_speech_end_ignores_trailing_silence():
    clip = np.concatenate([silence(0.2), tone(1.0), silence(0.8)])
    assert speech_end_s(clip, RATE) == pytest.approx(1.2, abs=0.011)


def test_speech_end_ignores_a_click_after_the_last_word():
    # Speech ends at 1.2 s; a 60 ms click at 1.9 s must not move the end.
    clip = np.concatenate([silence(0.2), tone(1.0), silence(0.7), tone(0.06), silence(0.3)])
    assert speech_end_s(clip, RATE) == pytest.approx(1.2, abs=0.011)


def test_timed_levels_onset_after():
    # 10 ms frames arriving at 0.00, 0.01, ...; speech starts at frame 50 (0.50 s)
    arrival = [0.01 * (i + 1) for i in range(100)]
    levels = [-90.0] * 50 + [-20.0] * 50
    tl = TimedLevels(arrival_s=arrival, level_db=levels)
    assert tl.onset_after(0.2) == pytest.approx(0.50)
    assert tl.onset_after(2.0) is None
