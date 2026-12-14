"""The TTS bench end to end, with fake services (no network, no keys).

Skipped when the LiveKit packages are not installed (the CI installs only the core).
"""

import asyncio
import json

import numpy as np
import pytest

pytest.importorskip("livekit.rtc")

from livekit import rtc  # noqa: E402
from livekit.agents import stt as stt_mod  # noqa: E402

from svbench import tts_bench  # noqa: E402
from svbench.dataset import Clip  # noqa: E402
from svbench.registry import ServiceSpec  # noqa: E402


class _Synth:
    def __init__(self, frame):
        self.frame = frame


class FakeTTS:
    def synthesize(self, text):
        async def gen():
            pcm = (0.2 * np.sin(np.arange(2400) / 5) * 32767).astype(np.int16)
            yield _Synth(rtc.AudioFrame(pcm.tobytes(), 24000, 1, len(pcm)))

        return gen()


class _Alt:
    def __init__(self, text):
        self.text = text


class _Event:
    def __init__(self, text):
        self.type = stt_mod.SpeechEventType.FINAL_TRANSCRIPT
        self.alternatives = [_Alt(text)]


class _Stream:
    def __init__(self):
        self.q = asyncio.Queue()

    def push_frame(self, frame):
        pass

    def end_input(self):
        self.q.put_nowait(_Event("මගේ order එක"))
        self.q.put_nowait(None)

    async def aclose(self):
        pass

    def __aiter__(self):
        return self

    async def __anext__(self):
        item = await self.q.get()
        if item is None:
            raise StopAsyncIteration
        return item


class StreamingOnlySTT:
    """Like Azure: streaming works, one-shot recognize() does not."""

    class capabilities:  # noqa: N801
        offline_recognize = False

    def stream(self):
        return _Stream()

    async def recognize(self, frame):
        raise NotImplementedError("does not support single frame recognition")


def test_tts_bench_streams_to_a_streaming_only_judge(tmp_path, monkeypatch):
    def fake_build(spec, lane=None):
        return FakeTTS() if spec.kind == "tts" else StreamingOnlySTT()

    monkeypatch.setattr(tts_bench, "build_service", fake_build)
    monkeypatch.setattr("svbench.stt_bench.TRAILING_SILENCE_S", 0.02)
    tts = ServiceSpec(
        id="fake-tts", kind="tts", provider="x", class_name="TTS", languages={"mixed": "v"}
    )
    judge = ServiceSpec(
        id="fake-judge", kind="stt", provider="x", class_name="STT", languages={"mixed": "si"}
    )
    clip = Clip("mx-1", "mixed", "a.wav", "මගේ order එක", "s", "t", "CC-BY-4.0", "public")

    path = asyncio.run(tts_bench.run([tts], judge, [clip], out_dir=str(tmp_path)))
    row = json.loads(open(path, encoding="utf-8").readline())
    assert "error" not in row, row.get("error")
    assert row["hypothesis"] == "මගේ order එක"
    assert row["ttfb_ms"] is not None
