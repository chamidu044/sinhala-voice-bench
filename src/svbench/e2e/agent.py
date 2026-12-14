"""The agent under test: an ordinary LiveKit voice agent built from a pipeline YAML.

Run it in its own terminal (with `livekit-server --dev` running):

    SVBENCH_PIPELINE=configs/pipelines/p1-azure.yaml python -m svbench.e2e.agent dev

On Windows PowerShell:

    $env:SVBENCH_PIPELINE="configs/pipelines/p1-azure.yaml"; python -m svbench.e2e.agent dev

It joins every new room automatically. The caller bot (caller.py) then creates
a room, talks to it and measures how long replies take.

Nothing here is benchmark-specific on purpose. The agent is set up the way a
builder in Sri Lanka would set up a real one, so the numbers mean something.
The only extra is that we log LiveKit's own per-stage timings (STT, LLM time
to first token, TTS time to first byte) next to the caller-side measurement.
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from livekit.agents import Agent, AgentServer, AgentSession, JobContext, cli

from ..registry import build_service, load_pipeline

load_dotenv(override=True)  # the repo .env wins over keys exported in your shell
log = logging.getLogger("svbench.agent")

server = AgentServer()


def _metrics_path(pipeline_id: str, room: str) -> Path:
    out = Path(os.environ.get("SVBENCH_METRICS_DIR", "results/agent-metrics")) / pipeline_id
    out.mkdir(parents=True, exist_ok=True)
    return out / f"{room}.jsonl"


@server.rtc_session()
async def entrypoint(ctx: JobContext) -> None:
    spec = load_pipeline(os.environ["SVBENCH_PIPELINE"])
    await ctx.connect()

    if spec.is_realtime:
        # Speech in, speech out (for example Gemini Live). No separate STT or TTS.
        session = AgentSession(llm=build_service(spec.realtime, spec.lane))
    else:
        from livekit.plugins import silero

        # Turn-taking: LiveKit's turn detector model does not support Sinhala
        # (checked Dec 2026), so we use voice activity detection plus the STT's
        # own end-of-speech signal. This is what a Sinhala builder would use today.
        session = AgentSession(
            stt=build_service(spec.stt, spec.lane),
            llm=build_service(spec.llm, spec.lane),
            tts=build_service(spec.tts, spec.lane),
            vad=silero.VAD.load(),
        )

    metrics_file = _metrics_path(spec.id, ctx.room.name).open("a", encoding="utf-8")

    @session.on("metrics_collected")
    def _on_metrics(ev) -> None:  # type: ignore[no-untyped-def]
        try:
            data = ev.metrics.model_dump(mode="json")
        except Exception:
            data = {"repr": repr(ev.metrics)}
        metrics_file.write(json.dumps({"pipeline_id": spec.id, **data}, ensure_ascii=False) + "\n")
        metrics_file.flush()

    ctx.add_shutdown_callback(lambda: metrics_file.close())

    await session.start(agent=Agent(instructions=spec.instructions), room=ctx.room)
    if spec.greeting:
        if spec.is_realtime:
            await session.generate_reply(instructions=f"Greet the caller with: {spec.greeting}")
        else:
            await session.say(spec.greeting)


if __name__ == "__main__":
    cli.run_app(server)
