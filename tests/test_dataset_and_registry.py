import json
from pathlib import Path

import pytest

from svbench.dataset import ManifestError, load_manifest, select
from svbench.registry import load_pipeline, load_services

ROOT = Path(__file__).resolve().parents[1]


def _row(i, lane="si", split="public"):
    return {
        "clip_id": f"c{i}",
        "lane": lane,
        "audio": f"{lane}/c{i}.wav",
        "text": "x",
        "speaker_id": "s",
        "source": "t",
        "license": "CC-BY-4.0",
        "split": split,
    }


def test_manifest_roundtrip_and_select(tmp_path):
    p = tmp_path / "m.jsonl"
    rows = [_row(1), _row(2), _row(3, "mixed"), _row(4, "en", "hidden")]
    p.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    clips = load_manifest(p)
    assert len(clips) == 4
    assert [c.clip_id for c in select(clips, limit=1)] == ["c1", "c3", "c4"]
    assert [c.clip_id for c in select(clips, lanes=["si"])] == ["c1", "c2"]


def test_manifest_rejects_bad_lane(tmp_path):
    p = tmp_path / "m.jsonl"
    p.write_text(json.dumps(_row(1, "tamil")), encoding="utf-8")
    with pytest.raises(ManifestError):
        load_manifest(p)


def test_example_manifest_is_valid():
    assert len(load_manifest(ROOT / "data/manifest.example.jsonl")) == 4


def test_all_configs_parse():
    for kind in ("stt", "tts", "llm"):
        assert load_services(ROOT / "configs" / kind)
    for p in (ROOT / "configs/pipelines").glob("*.yaml"):
        spec = load_pipeline(p, ROOT / "configs")
        assert spec.id == p.stem
        if spec.id.startswith("fake"):
            continue
        assert spec.is_realtime or (spec.stt and spec.llm and spec.tts)


def test_aws_region_comes_from_aws_default_region(monkeypatch):
    pytest.importorskip("livekit.plugins.aws")
    from svbench.registry import build_service, load_service

    monkeypatch.delenv("AWS_REGION", raising=False)
    monkeypatch.setenv("AWS_DEFAULT_REGION", "ap-south-1")
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "x")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "x")
    stt = build_service(load_service(ROOT / "configs/stt/aws.yaml"), "si")
    assert stt._config.region == "ap-south-1"


def test_awscrt_invalid_state_noise_is_hidden(monkeypatch):
    import sys
    from concurrent.futures import InvalidStateError
    from types import SimpleNamespace

    from svbench import cli

    seen = []
    monkeypatch.setattr(sys, "unraisablehook", seen.append)
    cli._quiet_awscrt_noise()

    def tb_from(filename):
        code = SimpleNamespace(co_filename=filename)
        return SimpleNamespace(tb_frame=SimpleNamespace(f_code=code))

    noise = SimpleNamespace(exc_type=InvalidStateError, exc_traceback=tb_from("/x/awscrt/http.py"))
    other = SimpleNamespace(exc_type=InvalidStateError, exc_traceback=tb_from("/x/mine.py"))
    sys.unraisablehook(noise)
    sys.unraisablehook(other)
    assert seen == [other]
