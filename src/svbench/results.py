"""Results are plain JSON Lines files: one line per measurement.

We store raw outputs (the transcript a service returned, timestamps), not just
scores. That way, if we ever fix a bug in the scorer, we can re-score old runs
without paying the providers again.

Every run gets its own file: results/<date>/<bench>-<run_id>.jsonl
"""

from __future__ import annotations

import datetime as _dt
import json
import platform
import uuid
from collections.abc import Iterator
from importlib import metadata
from pathlib import Path
from typing import Any


def _version(pkg: str) -> str | None:
    try:
        return metadata.version(pkg)
    except metadata.PackageNotFoundError:
        return None


def environment_info() -> dict[str, Any]:
    """Versions that affect results. Written into every row so a number can be traced."""
    return {
        "python": platform.python_version(),
        "svbench": _version("sinhala-voice-bench"),
        "livekit_agents": _version("livekit-agents"),
    }


class ResultWriter:
    def __init__(
        self, bench: str, out_dir: str | Path = "results", resume: str | Path | None = None
    ):
        if resume:
            # Keep adding to an interrupted run, under its own run id.
            self.path = Path(resume)
            first = next(
                (ln for ln in self.path.read_text(encoding="utf-8").splitlines() if ln.strip()),
                None,
            )
            self.run_id = json.loads(first)["run_id"] if first else self.path.stem.split("-", 1)[1]
        else:
            today = _dt.date.today().isoformat()
            self.run_id = f"{today}-{uuid.uuid4().hex[:6]}"
            self.path = Path(out_dir) / today / f"{bench}-{self.run_id}.jsonl"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.bench = bench
        self._env = environment_info()
        self._fh = self.path.open("a", encoding="utf-8")

    def write(self, **row: Any) -> None:
        row = {
            "bench": self.bench,
            "run_id": self.run_id,
            "recorded_at": _dt.datetime.now(_dt.UTC).isoformat(timespec="seconds"),
            **row,
            "env": self._env,
        }
        self._fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        self._fh.flush()

    def close(self) -> None:
        self._fh.close()

    def __enter__(self) -> ResultWriter:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


def read_results(root: str | Path = "results") -> Iterator[dict[str, Any]]:
    for path in sorted(Path(root).glob("**/*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                yield json.loads(line)
