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
import json
import time
from pathlib import Path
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
# After the audio ends, stop waiting once no new final transcript has come in for this long.
# Some services (AWS) never close the stream on their own, so without this every clip
# waited the full FINAL_WAIT_S.
FINAL_QUIET_S = 4.0
# Closing a stream must not cost us a transcript we already have. Give the SDK this long,
# then let it finish closing in the background.
CLOSE_WAIT_S = 5.0
# Hard cap per request, so one stuck connection can't hang the whole run.
REQUEST_TIMEOUT_S = 45.0
# For services with a concurrency limit, the next request waits up to this long for the
# previous stream to finish closing. Otherwise the provider still counts the old stream
# as open (Azure error 4429), and the AWS SDK trips over two streams at once.
LIMITED_CLOSE_WAIT_S = 30.0


def _prepare_audio(clip: Clip, telephone: bool, data_dir: str | None) -> tuple[np.ndarray, int]:
    x, rate = load_mono(clip.audio_path(data_dir), target_rate=16000)
    if telephone:
        x, rate = telephone_copy(x, rate)
    return to_int16(x), rate


async def _stream_once(
    stt: Any, pcm: np.ndarray, rate: int, slow_closes: set[asyncio.Task] | None = None
) -> dict[str, Any]:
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

        await _wait_for_finals(consumer, lambda: last_final_at)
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
        await _close_quietly(stream, slow_closes)

    return {
        "hypothesis": " ".join(finals),
        # Time from the last word to the last final transcript.
        "finalisation_ms": round((last_final_at - speech_end) * 1000) if last_final_at else None,
    }


async def _wait_for_finals(consumer: asyncio.Task, last_final_at: Any) -> None:
    """Wait for the service to finish, or to go quiet, whichever comes first."""
    end_input_at = time.perf_counter()
    deadline = end_input_at + FINAL_WAIT_S
    while not consumer.done():
        now = time.perf_counter()
        if now >= deadline:
            return
        quiet_since = max(end_input_at, last_final_at() or end_input_at)
        if last_final_at() is not None and now - quiet_since >= FINAL_QUIET_S:
            return
        await asyncio.wait({consumer}, timeout=0.1)


# Close tasks that outlived CLOSE_WAIT_S. Kept here so Python doesn't destroy them
# half-way ("Task was destroyed but it is pending!"); run() waits for them at the end.
_closing: set[asyncio.Task] = set()


async def _close_quietly(stream: Any, slow_closes: set[asyncio.Task] | None = None) -> None:
    task = asyncio.ensure_future(stream.aclose())
    done, _ = await asyncio.wait({task}, timeout=CLOSE_WAIT_S)
    if task in done:
        if not task.cancelled() and task.exception() is not None:
            log.debug("closing the stream failed: %s", task.exception())
        return
    _closing.add(task)
    task.add_done_callback(_closing.discard)
    if slow_closes is not None:
        slow_closes.add(task)


async def _finish_closing(timeout: float = 30.0) -> None:
    if _closing:
        log.debug("waiting for %d streams to finish closing", len(_closing))
        await asyncio.wait(set(_closing), timeout=timeout)
        for t in list(_closing):
            t.cancel()
        await asyncio.gather(*_closing, return_exceptions=True)


def _hide_closed_stream_noise(loop: asyncio.AbstractEventLoop) -> None:
    """Don't print the AWS SDK's complaint about writing to a stream that already ended.

    It happens while a finished stream is being torn down, after its transcript is
    safely recorded. Every other unhandled error is still printed as usual.
    """
    default = loop.get_exception_handler()

    def handler(lp: asyncio.AbstractEventLoop, context: dict[str, Any]) -> None:
        if "HTTP_STREAM_HAS_COMPLETED" in str(context.get("exception", "")):
            return
        if default is not None:
            default(lp, context)
        else:
            lp.default_exception_handler(context)

    loop.set_exception_handler(handler)


def _row_key(r: dict[str, Any]) -> tuple[str, str, str, int]:
    return (r["service_id"], r["clip_id"], r["audio"], int(r.get("repeat", 0)))


def prepare_resume(path: str | Path) -> set[tuple[str, str, str, int]]:
    """Get an interrupted run file ready to continue, and return what is already done.

    Rows with an error or an empty transcript are taken out so they are tried again
    (the untouched file is kept next to it as .bak). Everything else counts as done
    and is not paid for twice.
    """
    path = Path(path)
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    keep = [ln for ln in lines if not _needs_retry(json.loads(ln))]
    if len(keep) != len(lines):
        backup = path.with_name(path.name + ".bak")
        backup.write_text("\n".join(lines) + "\n", encoding="utf-8")
        path.write_text("".join(ln + "\n" for ln in keep), encoding="utf-8")
        log.info("resume: retrying %d failed or empty rows (original kept in %s)",
                 len(lines) - len(keep), backup.name)
    return {_row_key(json.loads(ln)) for ln in keep}


def _needs_retry(r: dict[str, Any]) -> bool:
    return bool(r.get("error")) or not (r.get("hypothesis") or "").strip()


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
    resume: str | None = None,
) -> str:
    from livekit.agents.utils import http_context

    sem = asyncio.Semaphore(concurrency)
    # Per-service limits, e.g. Azure's free tier allows one live stream at a time.
    service_sems = {
        s.id: asyncio.Semaphore(s.max_concurrency) for s in services if s.max_concurrency
    }
    instances: dict[tuple[str, str], Any] = {}

    _hide_closed_stream_noise(asyncio.get_running_loop())
    async with http_context.open():
        done = prepare_resume(resume) if resume else set()
        with ResultWriter("stt", out_dir, resume=resume) as writer:

            async def one(spec: ServiceSpec, clip: Clip, telephone: bool, rep: int) -> None:
                key = (spec.id, clip.lane)
                if key not in instances:
                    instances[key] = build_service(spec, clip.lane)
                stt = instances[key]
                slow_closes: set[asyncio.Task] = set()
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
                        if spec.mode == "batch":
                            work = _batch_once(stt, pcm, rate)
                        else:
                            work = _stream_once(stt, pcm, rate, slow_closes)
                        row.update(await asyncio.wait_for(work, REQUEST_TIMEOUT_S))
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
                    # Hold this service's slot until the old stream is really closed.
                    if spec.id in service_sems and slow_closes:
                        await asyncio.wait(slow_closes, timeout=LIMITED_CLOSE_WAIT_S)

            tasks = [
                one(spec, clip, tel, rep)
                # Repeats run one after another per clip, so the same audio is
                # never sent to a service twice at the same moment.
                for rep in range(repeats)
                for spec in services
                for clip in clips
                if clip.lane in spec.languages
                for tel in telephone_modes
                if (spec.id, clip.clip_id, "8k-phone" if tel else "16k", rep) not in done
            ]
            log.info("running %d STT requests%s", len(tasks), f" ({len(done)} already done)" if done else "")
            await asyncio.gather(*tasks)

            await _finish_closing()
            for inst in instances.values():
                close = getattr(inst, "aclose", None)
                if close:
                    await close()
            return str(writer.path)
