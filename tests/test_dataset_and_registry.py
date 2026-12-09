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
