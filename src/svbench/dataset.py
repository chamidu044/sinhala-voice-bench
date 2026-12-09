"""The test set: a manifest file that lists every clip, and where its audio lives.

The audio itself is NOT stored in this Git repo. It lives on Hugging Face (or on
your disk while you build it), and the path is set with SVBENCH_DATA_DIR.
The manifest (data/manifest.jsonl) is small text and is versioned in Git, so
anyone can see exactly which clips a result was computed on.

One line of the manifest looks like this:

    {"clip_id": "mx-0007", "lane": "mixed", "audio": "mixed/mx-0007.wav",
     "text": "මගේ order එක තාම deliver වෙලා නෑ", "speaker_id": "spk03",
     "source": "recorded-2026", "license": "CC-BY-4.0", "split": "public"}

lane is one of: "si" (Sinhala), "en" (Sri Lankan English), "mixed" (code-mixed).
split is "public" or "hidden". Hidden clips are scored but never published,
so nobody can tune a model on them.
"""

from __future__ import annotations

import json
import os
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

LANES = ("si", "en", "mixed")
REQUIRED_FIELDS = ("clip_id", "lane", "audio", "text", "speaker_id", "source", "license", "split")


@dataclass(frozen=True)
class Clip:
    clip_id: str
    lane: str
    audio: str
    text: str
    speaker_id: str
    source: str
    license: str
    split: str

    def audio_path(self, data_dir: str | Path | None = None) -> Path:
        root = Path(data_dir or os.environ.get("SVBENCH_DATA_DIR", "data/audio"))
        return root / self.audio


class ManifestError(ValueError):
    pass


def load_manifest(path: str | Path) -> list[Clip]:
    clips: list[Clip] = []
    seen: set[str] = set()
    for n, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), start=1):
        line = line.strip()
        if not line:
            continue
        row = json.loads(line)
        missing = [f for f in REQUIRED_FIELDS if f not in row]
        if missing:
            raise ManifestError(f"line {n}: missing {missing}")
        if row["lane"] not in LANES:
            raise ManifestError(f"line {n}: lane must be one of {LANES}, got {row['lane']!r}")
        if row["split"] not in ("public", "hidden"):
            raise ManifestError(f"line {n}: split must be 'public' or 'hidden'")
        if row["clip_id"] in seen:
            raise ManifestError(f"line {n}: duplicate clip_id {row['clip_id']}")
        seen.add(row["clip_id"])
        clips.append(Clip(**{f: row[f] for f in REQUIRED_FIELDS}))
    return clips


def select(
    clips: list[Clip], lanes: list[str] | None = None, limit: int | None = None
) -> Iterator[Clip]:
    """Filter by lane and optionally take the first `limit` clips of each lane (for smoke tests)."""
    taken: dict[str, int] = {}
    for c in clips:
        if lanes and c.lane not in lanes:
            continue
        if limit is not None and taken.get(c.lane, 0) >= limit:
            continue
        taken[c.lane] = taken.get(c.lane, 0) + 1
        yield c
