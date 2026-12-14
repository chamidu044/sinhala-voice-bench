"""A fake agent with a KNOWN reply delay, used to check our stopwatch.

Before trusting any latency number, we point the caller bot at this agent.
It does no speech recognition at all. It just listens for the caller's audio
to go quiet, waits exactly SVBENCH_FAKE_DELAY_MS, and plays a beep.

So the true delay, counted from the end of the caller's words, is:

    silence it waits to be sure the caller stopped (HANGOVER_MS)
  + the delay we chose (SVBENCH_FAKE_DELAY_MS)

If the caller bot measures something close to that (within about 100 ms),
the harness is trustworthy. Whatever is left over is network and buffering,
which real agents pay too.

    SVBENCH_FAKE_DELAY_MS=1000 python -m svbench.e2e.fake_agent dev
"""

from __future__ import annotations

import asyncio
import os
import time

import numpy as np
from dotenv import load_dotenv
from livekit import rtc
from livekit.agents import AgentServer, JobContext, cli

from ..metrics.latency import DEFAULT_THRESHOLD_DBFS, frame_dbfs

load_dotenv(override=True)  # the repo .env wins over keys exported in your shell

RATE = 16000
FRAME_MS = 10
HANGOVER_MS = 500
server = AgentServer()


def _beep(seconds: float, freq: float = 440.0) -> np.ndarray:
    t = np.arange(int(RATE * seconds)) / RATE
    return (0.3 * np.sin(2 * np.pi * freq * t) * 32767).astype(np.int16)


async def _play(source: rtc.AudioSource, pcm: np.ndarray) -> None:
    hop = RATE * FRAME_MS // 1000
    for start in range(0, len(pcm), hop):
        chunk = pcm[start : start + hop]
        if len(chunk) < hop:
            chunk = np.pad(chunk, (0, hop - len(chunk)))
        await source.capture_frame(rtc.AudioFrame(chunk.tobytes(), RATE, 1, hop))


async def _keep_silent(source: rtc.AudioSource, busy: asyncio.Event) -> None:
    """Send silence while not beeping, so the track behaves like a real agent's."""
    hop = RATE * FRAME_MS // 1000
    silence = np.zeros(hop, dtype=np.int16).tobytes()
    while True:
        if not busy.is_set():
            await source.capture_frame(rtc.AudioFrame(silence, RATE, 1, hop))
        else:
            await asyncio.sleep(FRAME_MS / 1000)


@server.rtc_session()
async def entrypoint(ctx: JobContext) -> None:
    delay_s = int(os.environ.get("SVBENCH_FAKE_DELAY_MS", "1000")) / 1000
    await ctx.connect()

    source = rtc.AudioSource(RATE, 1, queue_size_ms=50)
    track = rtc.LocalAudioTrack.create_audio_track("fake-agent", source)
    await ctx.room.local_participant.publish_track(
        track, rtc.TrackPublishOptions(source=rtc.TrackSource.SOURCE_MICROPHONE)
    )
    busy = asyncio.Event()
    asyncio.create_task(_keep_silent(source, busy))

    async def speak(seconds: float) -> None:
        busy.set()
        await _play(source, _beep(seconds))
        busy.clear()

    async def reply_after(seconds: float) -> None:
        # A separate task, so we keep reading the caller's audio while we wait.
        await asyncio.sleep(seconds)
        await speak(1.0)

    await speak(0.5)  # greeting

    caller_track: rtc.RemoteAudioTrack | None = None
    while caller_track is None:
        for p in ctx.room.remote_participants.values():
            for pub in p.track_publications.values():
                if pub.track and pub.kind == rtc.TrackKind.KIND_AUDIO:
                    caller_track = pub.track  # type: ignore[assignment]
        await asyncio.sleep(0.05)

    stream = rtc.AudioStream(caller_track, sample_rate=RATE, num_channels=1, frame_size_ms=FRAME_MS)
    talking = False
    quiet_since: float | None = None
    async for ev in stream:
        level = frame_dbfs(np.frombuffer(ev.frame.data, dtype=np.int16), RATE)
        loud = len(level) > 0 and level.max() > DEFAULT_THRESHOLD_DBFS
        now = time.perf_counter()
        if loud:
            talking, quiet_since = True, None
        elif talking:
            quiet_since = quiet_since or now
            if (now - quiet_since) * 1000 >= HANGOVER_MS:
                talking, quiet_since = False, None
                asyncio.create_task(reply_after(delay_s))


if __name__ == "__main__":
    cli.run_app(server)
