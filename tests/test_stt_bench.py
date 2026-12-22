import asyncio
import time

import numpy as np
import pytest

pytest.importorskip("livekit.rtc")

from livekit.agents import stt as stt_mod  # noqa: E402

from svbench import stt_bench  # noqa: E402


class StuckStream:
    """Like the AWS stream: sends a final, never ends, and hangs when closed."""

    def __init__(self):
        self.q: asyncio.Queue = asyncio.Queue()
        self.frames = 0

    def push_frame(self, frame):
        self.frames += 1
        if self.frames == 20:
            self.q.put_nowait(
                stt_mod.SpeechEvent(
                    type=stt_mod.SpeechEventType.FINAL_TRANSCRIPT,
                    alternatives=[stt_mod.SpeechData(language="en", text="hello there")],
                )
            )

    def end_input(self):
        pass

    def __aiter__(self):
        return self

    async def __anext__(self):
        return await self.q.get()

    async def aclose(self):
        await asyncio.sleep(3600)


class StuckSTT:
    def stream(self):
        return StuckStream()


def test_a_stuck_stream_still_returns_its_transcript(monkeypatch):
    monkeypatch.setattr(stt_bench, "TRAILING_SILENCE_S", 0.1)
    monkeypatch.setattr(stt_bench, "FINAL_QUIET_S", 0.3)
    monkeypatch.setattr(stt_bench, "CLOSE_WAIT_S", 0.2)
    rate = 16000
    t = np.arange(int(rate * 0.5)) / rate
    pcm = (8000 * np.sin(2 * np.pi * 300 * t)).astype(np.int16)

    async def go():
        t0 = time.perf_counter()
        out = await stt_bench._stream_once(StuckSTT(), pcm, rate)
        took = time.perf_counter() - t0
        await stt_bench._finish_closing(timeout=0.1)
        return out, took

    out, took = asyncio.run(go())
    assert out["hypothesis"] == "hello there"
    assert took < 2.0  # not FINAL_WAIT_S, and not stuck in aclose()


def test_closed_stream_noise_is_hidden_but_other_errors_are_not():
    seen = []

    async def go():
        loop = asyncio.get_running_loop()
        loop.set_exception_handler(lambda lp, ctx: seen.append(ctx["message"]))
        stt_bench._hide_closed_stream_noise(loop)
        handler = loop.get_exception_handler()
        handler(
            loop,
            {"message": "aws", "exception": RuntimeError("AWS_ERROR_HTTP_STREAM_HAS_COMPLETED")},
        )
        handler(loop, {"message": "real", "exception": RuntimeError("boom")})

    asyncio.run(go())
    assert seen == ["real"]
