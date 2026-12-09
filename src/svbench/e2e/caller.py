"""The caller bot: phones the agent, plays test clips, and times the replies.

What happens in one "call":

1. Create a fresh LiveKit room and join it as "caller". The agent worker joins too.
2. Wait for the agent's greeting to finish. We time it from when we joined
   (greeting latency).
3. For each clip: play it into the room at real-time speed, note the moment the
   words end, then listen. The first moment the agent's reply becomes audible
   gives us the response latency.
4. Wait for the reply to finish, then play the next clip.

We start a new call every few clips so the conversation history does not grow
forever, which would slow the LLM and make later turns unfair.

Everything is measured with one clock (time.perf_counter) on this machine, from
audio we actually received, so the numbers are what a real caller would hear.
"""

from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import soundfile as sf
import soxr

from ..audio import load_mono, telephone_copy, to_int16
from ..dataset import Clip
from ..metrics.latency import FRAME_MS, TimedLevels, frame_dbfs, speech_end_s
from ..results import ResultWriter
from .common import livekit_settings, make_token, new_room_name

log = logging.getLogger("svbench.caller")

RATE = 16000
REPLY_TIMEOUT_S = 20.0
QUIET_TO_FINISH_S = 1.5  # this much silence means the agent finished talking
MAX_REPLY_S = 40.0


@dataclass
class CallSettings:
    pipeline_id: str
    telephone: bool = False
    turns_per_call: int = 8
    save_audio: bool = False
    data_dir: str | None = None


class _Ear:
    """Records loudness of everything the agent sends, with arrival times."""

    def __init__(self) -> None:
        self.levels = TimedLevels(arrival_s=[], level_db=[])
        self.pcm: list[np.ndarray] = []
        self.task: asyncio.Task | None = None

    async def listen(self, track) -> None:  # type: ignore[no-untyped-def]
        from livekit import rtc

        stream = rtc.AudioStream(track, sample_rate=RATE, num_channels=1, frame_size_ms=FRAME_MS)
        async for ev in stream:
            pcm = np.frombuffer(ev.frame.data, dtype=np.int16)
            level = frame_dbfs(pcm, RATE)
            self.levels.arrival_s.append(time.perf_counter())
            self.levels.level_db.append(float(level.max()) if len(level) else -120.0)
            self.pcm.append(pcm.copy())

    def last_loud_time(self, threshold_db: float = -45.0) -> float | None:
        for t, db in zip(
            reversed(self.levels.arrival_s), reversed(self.levels.level_db), strict=True
        ):
            if db > threshold_db:
                return t
        return None

    async def wait_until_quiet(self, quiet_s: float, max_wait_s: float) -> None:
        start = time.perf_counter()
        while time.perf_counter() - start < max_wait_s:
            last = self.last_loud_time()
            if last is None or time.perf_counter() - last >= quiet_s:
                return
            await asyncio.sleep(0.05)

    async def wait_for_onset(self, after: float, timeout_s: float) -> float | None:
        deadline = time.perf_counter() + timeout_s
        while time.perf_counter() < deadline:
            onset = self.levels.onset_after(after)
            if onset is not None:
                return onset
            await asyncio.sleep(0.02)
        return None


class _Mouth:
    """Publishes the caller's microphone track: silence, or a test clip when asked."""

    def __init__(self, source) -> None:  # type: ignore[no-untyped-def]
        self.source = source
        self._clip: asyncio.Queue[tuple[np.ndarray, asyncio.Future]] = asyncio.Queue()

    async def run(self) -> None:
        from livekit import rtc

        hop = RATE * FRAME_MS // 1000
        silence = np.zeros(hop, dtype=np.int16)
        t0 = time.perf_counter()
        n = 0
        current: np.ndarray | None = None
        pos = 0
        done: asyncio.Future | None = None
        while True:
            if current is None and not self._clip.empty():
                current, done = self._clip.get_nowait()
                pos = 0
            if current is not None:
                chunk = current[pos : pos + hop]
                if len(chunk) < hop:
                    chunk = np.pad(chunk, (0, hop - len(chunk)))
                pos += hop
            else:
                chunk = silence
            await self.source.capture_frame(rtc.AudioFrame(chunk.tobytes(), RATE, 1, hop))
            if current is not None and pos >= len(current):
                assert done is not None
                done.set_result(time.perf_counter())  # when the last frame left our queue
                current, done = None, None
            n += 1
            # Real-time pacing against a fixed start, so timing errors do not add up.
            await asyncio.sleep(max(0.0, t0 + n * FRAME_MS / 1000 - time.perf_counter()))

    async def say(self, pcm: np.ndarray) -> tuple[float, float]:
        """Play a clip. Returns (start_time, end_time) of the clip on our clock."""
        fut: asyncio.Future = asyncio.get_running_loop().create_future()
        start = time.perf_counter()
        await self._clip.put((pcm, fut))
        end = await fut
        return start, end


def _load_clip(clip: Clip, telephone: bool, data_dir: str | None) -> tuple[np.ndarray, float]:
    """Load a clip at 16 kHz. In telephone mode it first goes through an 8 kHz phone line simulation."""
    x, rate = load_mono(clip.audio_path(data_dir), target_rate=RATE)
    if telephone:
        narrow, nrate = telephone_copy(x, rate)
        x = soxr.resample(narrow, nrate, RATE).astype(np.float32)
    return to_int16(x), speech_end_s(x, RATE)


async def _one_call(clips: list[Clip], settings: CallSettings, writer: ResultWriter) -> None:
    from livekit import rtc

    url, _, _ = livekit_settings()
    room_name = new_room_name(settings.pipeline_id)
    room = rtc.Room()
    ear = _Ear()

    @room.on("track_subscribed")
    def _on_track(track, publication, participant) -> None:  # type: ignore[no-untyped-def]
        if track.kind == rtc.TrackKind.KIND_AUDIO and ear.task is None:
            ear.task = asyncio.create_task(ear.listen(track))

    joined_at = time.perf_counter()
    await room.connect(url, make_token(room_name, "caller"))
    source = rtc.AudioSource(RATE, 1, queue_size_ms=50)
    track = rtc.LocalAudioTrack.create_audio_track("caller-mic", source)
    await room.local_participant.publish_track(
        track, rtc.TrackPublishOptions(source=rtc.TrackSource.SOURCE_MICROPHONE)
    )
    mouth = _Mouth(source)
    mouth_task = asyncio.create_task(mouth.run())

    base = {
        "pipeline_id": settings.pipeline_id,
        "room": room_name,
        "audio": "8k-phone" if settings.telephone else "16k",
    }
    try:
        greeting_onset = await ear.wait_for_onset(joined_at, timeout_s=REPLY_TIMEOUT_S)
        writer.write(
            **base,
            kind="greeting",
            greeting_latency_ms=round((greeting_onset - joined_at) * 1000)
            if greeting_onset
            else None,
        )
        await ear.wait_until_quiet(QUIET_TO_FINISH_S, MAX_REPLY_S)

        for clip in clips:
            pcm, words_end = _load_clip(clip, settings.telephone, settings.data_dir)
            start, _file_end = await mouth.say(pcm)
            speech_end = start + words_end  # end of the words, not of the file
            onset = await ear.wait_for_onset(speech_end, timeout_s=REPLY_TIMEOUT_S)
            row = {
                **base,
                "kind": "turn",
                "clip_id": clip.clip_id,
                "lane": clip.lane,
                "split": clip.split,
                "response_latency_ms": round((onset - speech_end) * 1000) if onset else None,
            }
            if onset is None:
                row["error"] = "no reply within timeout"
            writer.write(**row)
            await ear.wait_until_quiet(QUIET_TO_FINISH_S, MAX_REPLY_S)
    finally:
        if settings.save_audio and ear.pcm:
            out = Path(writer.path.parent) / f"e2e-audio-{writer.run_id}" / f"{room_name}.wav"
            out.parent.mkdir(parents=True, exist_ok=True)
            sf.write(out, np.concatenate(ear.pcm), RATE)
        mouth_task.cancel()
        if ear.task:
            ear.task.cancel()
        await room.disconnect()


async def run(clips: list[Clip], settings: CallSettings, out_dir: str = "results") -> str:
    with ResultWriter("e2e", out_dir) as writer:
        for i in range(0, len(clips), settings.turns_per_call):
            batch = clips[i : i + settings.turns_per_call]
            log.info("call %d: %d clips", i // settings.turns_per_call + 1, len(batch))
            try:
                await _one_call(batch, settings, writer)
            except Exception as e:
                log.warning("call failed: %s", e)
                writer.write(
                    pipeline_id=settings.pipeline_id,
                    kind="call_error",
                    error=f"{type(e).__name__}: {e}",
                )
            await asyncio.sleep(2.0)  # let the agent worker clean up the old room
        return str(writer.path)
