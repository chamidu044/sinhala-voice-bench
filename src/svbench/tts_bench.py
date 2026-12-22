"""Text-to-speech bench: is the Sinhala voice understandable, and how fast does it start?

There is no good automatic "how natural does this sound" score for Sinhala yet
(models like UTMOS were trained mostly on English). So v0.1 measures
intelligibility with a round trip:

    text  ->  TTS service  ->  audio  ->  a fixed "judge" STT  ->  text again

and scores the character error rate between the two texts. Lower is better.
The judge is the same for every TTS service, so the comparison is fair even
though the judge itself makes mistakes. A human listening panel comes in v1.0.

We also record time to first audio byte (TTFB), which matters for how quickly
an agent can start replying.
"""

from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf
import soxr

from .dataset import Clip
from .registry import ServiceSpec, build_service
from .results import ResultWriter
from .stt_bench import _stream_once

log = logging.getLogger("svbench.tts")


async def _synthesize(tts: Any, text: str) -> tuple[np.ndarray, int, float | None]:
    chunks: list[np.ndarray] = []
    rate = 0
    t0 = time.perf_counter()
    ttfb = None
    async for ev in tts.synthesize(text):
        frame = ev.frame
        if ttfb is None:
            ttfb = (time.perf_counter() - t0) * 1000
        rate = frame.sample_rate
        pcm = np.frombuffer(frame.data, dtype=np.int16)
        if frame.num_channels > 1:
            pcm = pcm.reshape(-1, frame.num_channels).mean(axis=1).astype(np.int16)
        chunks.append(pcm)
    audio = np.concatenate(chunks) if chunks else np.zeros(0, dtype=np.int16)
    return audio, rate, ttfb


async def _transcribe(stt: Any, spec: ServiceSpec, pcm16: np.ndarray) -> str:
    """Use the judge the same way the STT bench does.

    Some services (Azure, for example) only offer streaming recognition, so we
    stream when the config says so or when the plugin cannot do one-shot requests.
    """
    from livekit import rtc

    one_shot = getattr(stt.capabilities, "offline_recognize", True)
    if spec.mode == "batch" and one_shot:
        ev = await stt.recognize(rtc.AudioFrame(pcm16.tobytes(), 16000, 1, len(pcm16)))
        return ev.alternatives[0].text.strip() if ev.alternatives else ""
    result = await _stream_once(stt, pcm16, 16000)
    return result["hypothesis"]


async def run(
    tts_services: list[ServiceSpec],
    judge: ServiceSpec,
    clips: list[Clip],
    *,
    out_dir: str = "results",
) -> str:
    from livekit.agents.utils import http_context

    async with http_context.open():
        with ResultWriter("tts", out_dir) as writer:
            audio_dir = writer.path.parent / f"tts-audio-{writer.run_id}"
            judges: dict[str, Any] = {}
            for spec in tts_services:
                said: set[tuple[str, str]] = set()
                for clip in clips:
                    if clip.lane not in spec.languages:
                        continue
                    # Several speakers read the same script line; a voice only needs to say it once.
                    if (clip.lane, clip.text) in said:
                        continue
                    said.add((clip.lane, clip.text))
                    row: dict[str, Any] = {
                        "service_id": spec.id,
                        "provider": spec.provider,
                        "clip_id": clip.clip_id,
                        "lane": clip.lane,
                        "split": clip.split,
                        "reference": clip.text,
                        "judge_service_id": judge.id,
                    }
                    try:
                        tts = build_service(spec, clip.lane)
                        audio, rate, ttfb = await _synthesize(tts, clip.text)
                        row["ttfb_ms"] = round(ttfb) if ttfb is not None else None
                        row["audio_s"] = round(len(audio) / rate, 3) if rate else 0

                        wav = Path(audio_dir) / spec.id / f"{clip.clip_id}.wav"
                        wav.parent.mkdir(parents=True, exist_ok=True)
                        sf.write(wav, audio, rate)
                        row["audio_file"] = str(wav)

                        if clip.lane not in judges:
                            judges[clip.lane] = build_service(judge, clip.lane)
                        x16 = soxr.resample(audio.astype(np.float32) / 32768, rate, 16000)
                        pcm16 = (np.clip(x16, -1, 1) * 32767).astype(np.int16)
                        row["hypothesis"] = await _transcribe(judges[clip.lane], judge, pcm16)
                    except Exception as e:
                        log.warning("%s %s failed: %s", spec.id, clip.clip_id, e)
                        row["error"] = f"{type(e).__name__}: {e}"
                    writer.write(**row)
            return str(writer.path)
