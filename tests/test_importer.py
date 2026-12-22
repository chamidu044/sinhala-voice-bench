import json
import shutil

import pytest

from svbench import importer

PROMPTS = [
    importer.Prompt("si-001", "si", "මගේ ගිණුමේ ශේෂය"),
    importer.Prompt("en-001", "en", "Hello there"),
    importer.Prompt("mx-001", "mixed", "මගේ order එක"),
]


def touch(folder, *names):
    for n in names:
        (folder / n).write_bytes(b"")


def test_numbered_files_follow_script_order(tmp_path):
    touch(tmp_path, "Rec 2.m4a", "Rec 1.m4a", "Rec 3.m4a", "notes.txt")
    planned = importer.plan(tmp_path, PROMPTS, numbered=True, speaker="spk01")
    assert [(p.source.name, p.clip_id, p.audio) for p in planned] == [
        ("Rec 1.m4a", "spk01-si-001", "si/spk01-si-001.wav"),
        ("Rec 2.m4a", "spk01-en-001", "en/spk01-en-001.wav"),
        ("Rec 3.m4a", "spk01-mx-001", "mixed/spk01-mx-001.wav"),
    ]


def test_a_skipped_line_is_left_out(tmp_path):
    touch(tmp_path, "1.m4a", "3.m4a")
    planned = importer.plan(tmp_path, PROMPTS, numbered=True, speaker="spk02")
    assert [p.clip_id for p in planned] == ["spk02-si-001", "spk02-mx-001"]


def test_a_number_beyond_the_script_is_refused(tmp_path):
    touch(tmp_path, "1.m4a", "4.m4a")
    with pytest.raises(ValueError, match="must be 1 to 3"):
        importer.plan(tmp_path, PROMPTS, numbered=True, speaker="spk02")


def test_guide_style_names(tmp_path):
    touch(tmp_path, "spk07_mx-001.m4a")
    (p,) = importer.plan(tmp_path, PROMPTS, numbered=False, speaker=None)
    assert (p.speaker, p.prompt.prompt_id) == ("spk07", "mx-001")


def test_split_is_stable_and_roughly_thirty_percent():
    ids = [f"spk01-si-{i:03d}" for i in range(1000)]
    hidden = [importer.is_hidden(i, 0.3) for i in ids]
    assert hidden == [importer.is_hidden(i, 0.3) for i in ids]
    assert 0.25 < sum(hidden) / len(ids) < 0.35


def test_merge_replaces_same_clip(tmp_path):
    m = tmp_path / "manifest.jsonl"
    importer.merge_manifest(m, [{"clip_id": "a", "text": "old"}, {"clip_id": "b", "text": "x"}])
    total = importer.merge_manifest(m, [{"clip_id": "a", "text": "new"}])
    rows = [json.loads(line) for line in m.read_text(encoding="utf-8").splitlines()]
    assert total == 2 and rows[0] == {"clip_id": "a", "text": "new"}


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")
def test_convert_makes_16k_mono_wav(tmp_path):
    import subprocess

    import soundfile as sf

    src = tmp_path / "in.m4a"
    subprocess.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            "sine=f=300:d=0.5:r=48000",
            "-ac",
            "2",
            str(src),
        ],
        check=True,
    )
    dst = tmp_path / "out" / "x.wav"
    importer.convert(src, dst)
    info = sf.info(dst)
    assert (info.samplerate, info.channels, info.subtype) == (16000, 1, "PCM_16")
