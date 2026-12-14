"""Speech-to-text bench: send each clip to each service and save what comes back.

Streaming mode imitates a real call. Audio goes in 20 ms frames at real-time
speed (a 5-second clip takes 5 seconds to send), because a service can behave
differently when it gets the whole file at once. After the speech we send one
second of silence, like a caller pausing, so the service can finish its final
transcript.

We save the raw transcript and timing. Scoring happens later in report.py.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import time
from typing import Any

import numpy as np

from .audio import frames, load_mono, telephone_copy, to_int16
from .dataset import Clip
from .metrics.latency import speech_end_s
from .registry import ServiceSpec, build_service
from .results import ResultWriter

log = logging.getLogger("svbench.stt")

FRAME_MS = 20
TRAILING_SILENCE_S = 1.0
FINAL_WAIT_S = 15.0
# Hard cap per request, so one stuck connection can't hang the whole run.
REQUEST_TIMEOUT_S = 45.0


def _prepare_audio(clip: Clip, telephone: bool, data_dir: str | None) -> tuple[np.ndarray, int]:
    x, rate = load_mono(clip.audio_path(data_dir), target_rate=16000)
    if telephone:
        x, rate = telephone_copy(x, rate)
    return to_int16(x), rate


async def _stream_once(stt: Any, pcm: np.ndarray, rate: int) -> dict[str, Any]:
    from livekit import rtc
    from livekit.agents import stt as stt_mod

    stream = stt.stream()
    finals: list[str] = []
    last_final_at: float | None = None

    async def consume() -> None:
        nonlocal last_final_at
        async for ev in stream:
            if ev.type == stt_mod.SpeechEventType.FINAL_TRANSCRIPT and ev.alternatives:
                text = ev.alternatives[0].text.strip()
                if text:
                    finals.append(text)
                    last_final_at = time.perf_counter()

    consumer = asyncio.create_task(consume())

    def failed() -> BaseException | None:
        # If the provider rejects us (bad key, missing permission), the reader task
        # stops with the real error. Surface that instead of "stream is closed".
        if consumer.done() and not consumer.cancelled():
            return consumer.exception()
        return None

    hop = rate * FRAME_MS // 1000
    try:
        started = time.perf_counter()
        for n, chunk in enumerate(frames(pcm, rate, FRAME_MS)):
            if err := failed():
                raise err
            stream.push_frame(rtc.AudioFrame(chunk.tobytes(), rate, 1, hop))
            # Pace against the start time so small delays do not add up.
            await asyncio.sleep(max(0.0, started + (n + 1) * FRAME_MS / 1000 - time.perf_counter()))
        # Count from the end of the WORDS, not the end of the file. Recordings
        # usually have some silence at the end, and a good service may already
        # have finalised during it; timing from the file end gave negative numbers.
        speech_end = started + speech_end_s(pcm.astype(np.float32) / 32768, rate)

        silence = np.zeros(int(rate * TRAILING_SILENCE_S), dtype=np.int16)
        for chunk in frames(silence, rate, FRAME_MS):
            if err := failed():
                raise err
            stream.push_frame(rtc.AudioFrame(chunk.tobytes(), rate, 1, hop))
            await asyncio.sleep(FRAME_MS / 1000)
        stream.end_input()

        try:
            await asyncio.wait_for(asyncio.shield(consumer), timeout=FINAL_WAIT_S)
        except TimeoutError:
            pass
        if err := failed():
            raise err
    except RuntimeError as e:
        # push_frame raises "stream is closed" when the provider already hung up;
        # the reader task usually holds the real reason.
        raise (failed() or e) from None
    finally:
        if not consumer.done():
            consumer.cancel()
        await asyncio.gather(consumer, return_exceptions=True)  # never leave an unread error
        await stream.aclose()

    return {
        "hypothesis": " ".join(finals),
        # Time from the last word to the last final transcript.
        "finalisation_ms": round((last_final_at - speech_end) * 1000) if last_final_at else None,
    }


async def _batch_once(stt: Any, pcm: np.ndarray, rate: int) -> dict[str, Any]:
    from livekit import rtc

    frame = rtc.AudioFrame(pcm.tobytes(), rate, 1, len(pcm))
    t0 = time.perf_counter()
    ev = await stt.recognize(frame)
    text = ev.alternatives[0].text.strip() if ev.alternatives else ""
    return {"hypothesis": text, "request_ms": round((time.perf_counter() - t0) * 1000)}


async def run(
    services: list[ServiceSpec],
    clips: list[Clip],
    *,
    telephone_modes: tuple[bool, ...] = (False, True),
    concurrency: int = 4,
    repeats: int = 1,
    data_dir: str | None = None,
    out_dir: str = "results",
) -> str:
    from livekit.agents.utils import http_context

    sem = asyncio.Semaphore(concurrency)
    # Per-service limits, e.g. Azure's free tier allows one live stream at a time.
    service_sems = {
        s.id: asyncio.Semaphore(s.max_concurrency) for s in services if s.max_concurrency
    }
    instances: dict[tuple[str, str], Any] = {}

    async with http_context.open():
        with ResultWriter("stt", out_dir) as writer:

            async def one(spec: ServiceSpec, clip: Clip, telephone: bool, rep: int) -> None:
                key = (spec.id, clip.lane)
                if key not in instances:
                    instances[key] = build_service(spec, clip.lane)
                stt = instances[key]
                async with service_sems.get(spec.id, contextlib.nullcontext()), sem:
                    row: dict[str, Any] = {
                        "service_id": spec.id,
                        "provider": spec.provider,
                        "mode": spec.mode,
                        "clip_id": clip.clip_id,
                        "lane": clip.lane,
                        "split": clip.split,
                        "audio": "8k-phone" if telephone else "16k",
                        "reference": clip.text,
                        "price_usd_per_min": spec.price_usd_per_min,
                        "repeat": rep,
                    }
                    try:
                        pcm, rate = _prepare_audio(clip, telephone, data_dir)
                        row["duration_s"] = round(len(pcm) / rate, 3)
                        once = _batch_once if spec.mode == "batch" else _stream_once
                        row.update(await asyncio.wait_for(once(stt, pcm, rate), REQUEST_TIMEOUT_S))
                    except asyncio.CancelledError as e:
                        # Some SDKs cancel their own internal work and the cancel
                        # leaks out to us. Only a real Ctrl+C should stop the run.
                        task = asyncio.current_task()
                        if task is not None and task.cancelling():
                            raise
                        log.warning("%s %s failed: cancelled by the SDK", spec.id, clip.clip_id)
                        row["error"] = f"CancelledError: {e or 'cancelled by the provider SDK'}"
                    except Exception as e:  # keep going; a failed clip is a result too
                        why = str(e) or (
                            f"no answer within {REQUEST_TIMEOUT_S:.0f} s"
                            if isinstance(e, TimeoutError)
                            else "no details from the SDK"
                        )
                        log.warning("%s %s failed: %s", spec.id, clip.clip_id, why)
                        row["error"] = f"{type(e).__name__}: {why}"
                    writer.write(**row)

            tasks = [
                one(spec, clip, tel, rep)
                # Repeats run one after another per clip, so the same audio is
                # never sent to a service twice at the same moment.
                for rep in range(repeats)
                for spec in services
                for clip in clips
                if clip.lane in spec.languages
                for tel in telephone_modes
            ]
            log.info("running %d STT requests", len(tasks))
            await asyncio.gather(*tasks)

            for inst in instances.values():
                close = getattr(inst, "aclose", None)
                if close:
                    await close()
            return str(writer.path)
