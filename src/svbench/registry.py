"""Turn YAML configs into real LiveKit plugin objects.

This is what makes "add a provider" a config change. A service config says:

    provider: azure          # -> import livekit.plugins.azure
    class: STT               # -> livekit.plugins.azure.STT
    language_option: language
    languages: {si: si-LK, en: en-IN, mixed: si-LK}
    options: {}              # any extra keyword arguments for the plugin

and `build_service()` does the import and the call. API keys are never in the
YAML: each plugin reads its own environment variables (see .env.example).
"""

from __future__ import annotations

import importlib
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


@dataclass
class ServiceSpec:
    id: str
    kind: str  # "stt", "tts", "llm" or "realtime"
    provider: str
    class_name: str
    label: str = ""
    languages: dict[str, str] = field(default_factory=dict)
    language_option: str | None = None
    language_as_list: bool = False
    options: dict[str, Any] = field(default_factory=dict)
    price_usd_per_min: float | None = None
    price_note: str = ""
    mode: str = "stream"  # stt only: "stream" or "batch"
    max_concurrency: int | None = None  # free tiers often allow only 1 stream at a time
    notes: str = ""

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> ServiceSpec:
        d = dict(d)
        d["class_name"] = d.pop("class")
        known = set(cls.__dataclass_fields__)
        unknown = set(d) - known
        if unknown:
            raise ValueError(f"{d.get('id')}: unknown keys {sorted(unknown)}")
        return cls(**d)


def load_yaml(path: str | Path) -> dict[str, Any]:
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def load_service(path: str | Path) -> ServiceSpec:
    return ServiceSpec.from_dict(load_yaml(path))


def load_services(folder: str | Path) -> list[ServiceSpec]:
    return [load_service(p) for p in sorted(Path(folder).glob("*.yaml"))]


def _resolve(module: Any, dotted: str) -> Any:
    obj = module
    for part in dotted.split("."):
        obj = getattr(obj, part)
    return obj


def build_service(spec: ServiceSpec, lane: str | None = None) -> Any:
    """Create the plugin object (for example azure.STT(language="si-LK"))."""
    module = importlib.import_module(f"livekit.plugins.{spec.provider}")
    cls = _resolve(module, spec.class_name)
    kwargs = dict(spec.options)
    if spec.provider == "aws" and "region" not in kwargs:
        # LiveKit's AWS plugins read AWS_REGION (not AWS_DEFAULT_REGION) and
        # otherwise fall back to us-east-1. Use whichever one the user set.
        region = os.environ.get("AWS_REGION") or os.environ.get("AWS_DEFAULT_REGION")
        if region:
            kwargs["region"] = region
    if lane and spec.language_option:
        if lane not in spec.languages:
            raise ValueError(f"{spec.id} has no language code for lane {lane!r}")
        code = spec.languages[lane]
        kwargs[spec.language_option] = [code] if spec.language_as_list else code
    return cls(**kwargs)


@dataclass
class PipelineSpec:
    id: str
    label: str
    lane: str
    stt: ServiceSpec | None = None
    llm: ServiceSpec | None = None
    tts: ServiceSpec | None = None
    realtime: ServiceSpec | None = None
    instructions: str = ""
    greeting: str = ""

    @property
    def is_realtime(self) -> bool:
        return self.realtime is not None


def load_pipeline(path: str | Path, services_root: str | Path = "configs") -> PipelineSpec:
    """A pipeline file names its parts either by service file (stt: azure) or inline."""
    d = load_yaml(path)
    root = Path(services_root)

    def part(kind: str) -> ServiceSpec | None:
        value = d.get(kind)
        if value is None:
            return None
        if isinstance(value, str):  # reference to configs/<kind>/<name>.yaml
            return load_service(root / kind / f"{value}.yaml")
        return ServiceSpec.from_dict({"kind": kind, **value})

    return PipelineSpec(
        id=d["id"],
        label=d.get("label", d["id"]),
        lane=d.get("lane", "si"),
        stt=part("stt"),
        llm=part("llm"),
        tts=part("tts"),
        realtime=part("realtime"),
        instructions=d.get("instructions", ""),
        greeting=d.get("greeting", ""),
    )
