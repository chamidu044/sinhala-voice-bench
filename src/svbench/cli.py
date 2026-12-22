"""Command line entry point: `svbench <command>`.

    svbench check-env                 which API keys are set (never prints the keys)
    svbench import-recordings DIR     turn a folder of volunteer recordings into clips
    svbench validate-data             check the manifest and that every audio file exists
    svbench stt  --limit 5            smoke test: 5 clips per lane through every STT service
    svbench stt                       the full speech-to-text bench
    svbench stt --repeats 3           the same, three passes (use this for published numbers)
    svbench tts  --judge azure        the TTS round-trip bench
    svbench e2e  --pipeline configs/pipelines/p1-azure.yaml
    svbench report                    rebuild the leaderboard from results/

Run `svbench <command> --help` for options.
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from . import dataset, importer
from .registry import load_pipeline, load_service, load_services

ENV_GROUPS = {
    "Azure Speech": ["AZURE_SPEECH_KEY", "AZURE_SPEECH_REGION"],
    "AWS (Transcribe, Bedrock)": [
        "AWS_ACCESS_KEY_ID",
        "AWS_SECRET_ACCESS_KEY",
        "AWS_DEFAULT_REGION",
    ],
    "Google Cloud STT/TTS": ["GOOGLE_APPLICATION_CREDENTIALS", "GOOGLE_CLOUD_PROJECT"],
    "Gemini (LLM, Live)": ["GOOGLE_API_KEY"],
    "ElevenLabs (optional)": ["ELEVEN_API_KEY"],
    "OpenAI (optional)": ["OPENAI_API_KEY"],
    "LiveKit": ["LIVEKIT_URL", "LIVEKIT_API_KEY", "LIVEKIT_API_SECRET"],
    "Hugging Face": ["HF_TOKEN"],
}


def _services(folder: str, only: list[str] | None):
    specs = load_services(folder)
    if only:
        wanted = set(only)
        specs = [
            s for s in specs if s.id in wanted or Path(s.id).stem in wanted or s.provider in wanted
        ]
        if not specs:
            sys.exit(f"No services in {folder} match {only}")
    return specs


def _clips(args) -> list[dataset.Clip]:  # type: ignore[no-untyped-def]
    clips = dataset.load_manifest(args.manifest)
    return list(dataset.select(clips, lanes=args.lanes, limit=args.limit))


def cmd_check_env(args) -> int:  # type: ignore[no-untyped-def]
    print("Keys found in your environment / .env file (values are never shown):\n")
    for group, names in ENV_GROUPS.items():
        marks = ", ".join(f"{n} {'ok' if os.environ.get(n) else 'MISSING'}" for n in names)
        print(f"  {group:28s} {marks}")
    creds = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
    if creds and not Path(creds).exists():
        print(
            f"\n  Warning: GOOGLE_APPLICATION_CREDENTIALS points to {creds}, which does not exist."
        )
    return 0


def cmd_validate_data(args) -> int:  # type: ignore[no-untyped-def]
    clips = dataset.load_manifest(args.manifest)
    missing = [c for c in clips if not c.audio_path(args.data_dir).exists()]
    by_lane: dict[str, int] = {}
    for c in clips:
        by_lane[c.lane] = by_lane.get(c.lane, 0) + 1
    print(f"{len(clips)} clips in {args.manifest}: {by_lane}")
    hidden = sum(c.split == "hidden" for c in clips)
    print(f"hidden split: {hidden} ({hidden / max(len(clips), 1):.0%})")
    if missing:
        print(
            f"{len(missing)} audio files missing, for example {missing[0].audio_path(args.data_dir)}"
        )
        return 1
    print("all audio files found")
    return 0


def cmd_stt(args) -> int:  # type: ignore[no-untyped-def]
    from . import stt_bench

    services = _services(args.services_dir, args.service)
    modes = (False,) if args.no_phone else (False, True)
    path = asyncio.run(
        stt_bench.run(
            services,
            _clips(args),
            telephone_modes=modes,
            concurrency=args.concurrency,
            repeats=args.repeats,
            data_dir=args.data_dir,
            resume=args.resume,
        )
    )
    print(f"wrote {path}\nnext: svbench report")
    return 0


def cmd_tts(args) -> int:  # type: ignore[no-untyped-def]
    from . import tts_bench

    services = _services(args.services_dir, args.service)
    judge = load_service(Path("configs/stt") / f"{args.judge}.yaml")
    path = asyncio.run(tts_bench.run(services, judge, _clips(args)))
    print(f"wrote {path}\nnext: svbench report")
    return 0


def cmd_e2e(args) -> int:  # type: ignore[no-untyped-def]
    from .e2e import caller

    spec = load_pipeline(args.pipeline)
    lanes = args.lanes or [spec.lane]
    clips = list(
        dataset.select(dataset.load_manifest(args.manifest), lanes=lanes, limit=args.limit)
    )
    settings = caller.CallSettings(
        pipeline_id=args.pipeline_id or spec.id,
        telephone=args.phone,
        turns_per_call=args.turns_per_call,
        save_audio=args.save_audio,
        data_dir=args.data_dir,
    )
    print(f"Calling the agent for pipeline '{settings.pipeline_id}' with {len(clips)} clips.")
    print(
        "Make sure the agent worker is running with the same pipeline (see docs/getting-started.md)."
    )
    path = asyncio.run(caller.run(clips, settings))
    print(f"wrote {path}\nnext: svbench report")
    return 0


def cmd_report(args) -> int:  # type: ignore[no-untyped-def]
    from . import report

    md = report.build(
        args.results, readme=None if args.no_readme else "README.md", rules=args.rules
    )
    print(md)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="svbench", description="Sinhala Voice Bench")
    p.add_argument("-v", "--verbose", action="store_true")
    sub = p.add_subparsers(dest="command", required=True)

    def data_opts(sp: argparse.ArgumentParser) -> None:
        sp.add_argument("--manifest", default="data/manifest.jsonl")
        sp.add_argument(
            "--data-dir", default=None, help="folder with the audio (default: $SVBENCH_DATA_DIR)"
        )
        sp.add_argument("--lanes", nargs="*", choices=dataset.LANES, help="only these lanes")
        sp.add_argument(
            "--limit", type=int, default=None, help="at most N clips per lane (smoke test)"
        )

    sp = sub.add_parser("check-env", help="show which API keys are set")
    sp.set_defaults(func=cmd_check_env)

    sp = sub.add_parser("validate-data", help="check the manifest and audio files")
    sp.add_argument("--manifest", default="data/manifest.jsonl")
    sp.add_argument("--data-dir", default=None)
    sp.set_defaults(func=cmd_validate_data)

    sp = sub.add_parser("import-recordings", help="convert a folder of recordings into clips")
    importer.add_arguments(sp)
    sp.set_defaults(func=importer.run)

    sp = sub.add_parser("stt", help="run the speech-to-text bench")
    data_opts(sp)
    sp.add_argument("--services-dir", default="configs/stt")
    sp.add_argument(
        "--service", nargs="*", help="only these service ids, e.g. azure-stt aws-transcribe"
    )
    sp.add_argument("--no-phone", action="store_true", help="skip the 8 kHz phone-line copy")
    sp.add_argument("--concurrency", type=int, default=4)
    sp.add_argument(
        "--repeats",
        type=int,
        default=1,
        help="send every clip N times; services are not always consistent (3 for published runs)",
    )
    sp.add_argument(
        "--resume",
        metavar="RESULTS_FILE",
        help="continue an interrupted run: skip what that file already has, retry its failures",
    )
    sp.set_defaults(func=cmd_stt)

    sp = sub.add_parser("tts", help="run the TTS round-trip bench")
    data_opts(sp)
    sp.add_argument("--services-dir", default="configs/tts")
    sp.add_argument("--service", nargs="*")
    sp.add_argument(
        "--judge", default="azure", help="STT config file name used to transcribe TTS audio"
    )
    sp.set_defaults(func=cmd_tts)

    sp = sub.add_parser("e2e", help="call a running agent and measure response latency")
    data_opts(sp)
    sp.add_argument("--pipeline", required=True, help="pipeline YAML the agent worker is running")
    sp.add_argument("--pipeline-id", default=None, help="override the id, e.g. 'fake-1000ms'")
    sp.add_argument("--phone", action="store_true", help="send phone-line (8 kHz) audio")
    sp.add_argument("--turns-per-call", type=int, default=8)
    sp.add_argument("--save-audio", action="store_true", help="save what the caller heard")
    sp.set_defaults(func=cmd_e2e)

    sp = sub.add_parser("report", help="rebuild the leaderboard")
    sp.add_argument("--results", default="results")
    sp.add_argument("--no-readme", action="store_true", help="do not update README.md")
    sp.add_argument(
        "--rules",
        type=int,
        choices=(1, 2),
        default=2,
        help="scoring rules: 2 (default) or 1, the first published rules, written to leaderboard-rules1.*",
    )
    sp.set_defaults(func=cmd_report)
    return p


def _quiet_awscrt_noise() -> None:
    """Hide a harmless traceback from the AWS SDK.

    When a connection attempt is cancelled, awscrt later tries to set the result
    on the already-cancelled future and Python prints "Exception ignored ...
    InvalidStateError". Nothing is lost; real failures still show up as failed
    clips. Every other unraisable error is printed as usual.
    """
    default = sys.unraisablehook

    def hook(u: sys.UnraisableHookArgs) -> None:
        tb = u.exc_traceback
        from_awscrt = tb is not None and "awscrt" in tb.tb_frame.f_code.co_filename
        if u.exc_type.__name__ == "InvalidStateError" and from_awscrt:
            return
        default(u)

    sys.unraisablehook = hook


def main(argv: list[str] | None = None) -> int:
    _quiet_awscrt_noise()
    load_dotenv(override=True)  # the repo .env wins over keys exported in your shell
    args = build_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s %(name)s: %(message)s",
    )
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
