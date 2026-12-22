"""Turn a folder of phone recordings into benchmark clips.

Volunteers send one file per prompt. This module converts each file to 16 kHz
mono WAV, puts it under data/audio/<lane>/, and adds a line for it to the
manifest, using the script text from data/prompts/prompts.csv as the
transcript. It only needs the Python standard library plus a converter that is
already on most machines: ffmpeg, or afconvert (built into macOS).

Two ways to name the files:

* As the recording guide asks: ``spk07_mx-003.m4a`` (speaker, then prompt id).
* Numbered in script order: ``anything 1.m4a`` ... ``anything 60.m4a``. File 1 is
  the first line of prompts.csv, file 2 the second, and so on. Pass
  ``--numbered --speaker spk07`` for this.

The transcript is the script line, not what was really said. Listen to each
clip (or look at the clips where every service disagrees with the script) and
fix the text in the manifest when the speaker said something different.

Which clips are hidden is decided by a hash of the clip id, so it never changes
when you re-import or add more speakers.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

AUDIO_EXTS = {".m4a", ".wav", ".mp3", ".aac", ".ogg", ".opus", ".flac", ".caf"}
GUIDE_NAME = re.compile(r"^(spk\d+)_((?:si|en|mx)-\d+)$")
TRAILING_NUMBER = re.compile(r"(\d+)$")


@dataclass(frozen=True)
class Prompt:
    prompt_id: str
    lane: str
    text: str


@dataclass(frozen=True)
class Planned:
    source: Path
    speaker: str
    prompt: Prompt

    @property
    def clip_id(self) -> str:
        return f"{self.speaker}-{self.prompt.prompt_id}"

    @property
    def audio(self) -> str:
        return f"{self.prompt.lane}/{self.clip_id}.wav"


def load_prompts(path: str | Path) -> list[Prompt]:
    with open(path, encoding="utf-8", newline="") as f:
        return [Prompt(r["prompt_id"], r["lane"], r["text"]) for r in csv.DictReader(f)]


def plan(
    folder: str | Path, prompts: list[Prompt], *, numbered: bool, speaker: str | None
) -> list[Planned]:
    """Work out which prompt each file is, without touching anything."""
    files = [p for p in Path(folder).iterdir() if p.suffix.lower() in AUDIO_EXTS]
    by_id = {p.prompt_id: p for p in prompts}
    out: list[Planned] = []
    if numbered:
        if not speaker:
            raise ValueError("--numbered needs --speaker, for example --speaker spk01")
        numbered_files: dict[int, Path] = {}
        for f in files:
            m = TRAILING_NUMBER.search(f.stem)
            if not m:
                raise ValueError(f"{f.name}: no number at the end of the file name")
            n = int(m.group(1))
            if n in numbered_files:
                raise ValueError(f"two files are number {n}: {numbered_files[n].name}, {f.name}")
            numbered_files[n] = f
        too_high = [n for n in numbered_files if not 1 <= n <= len(prompts)]
        if too_high:
            raise ValueError(f"file numbers must be 1 to {len(prompts)}, got {sorted(too_high)}")
        skipped = [n for n in range(1, len(prompts) + 1) if n not in numbered_files]
        if skipped:
            print(f"note: no recording for line(s) {skipped}; those are simply left out")
        for n, f in sorted(numbered_files.items()):
            out.append(Planned(f, speaker, prompts[n - 1]))
    else:
        for f in sorted(files):
            m = GUIDE_NAME.match(f.stem)
            if not m:
                raise ValueError(f"{f.name}: expected a name like spk07_mx-003.m4a")
            if m.group(2) not in by_id:
                raise ValueError(f"{f.name}: prompt {m.group(2)} is not in prompts.csv")
            out.append(Planned(f, m.group(1), by_id[m.group(2)]))
    return out


def is_hidden(clip_id: str, share: float) -> bool:
    """Stable 'random' choice: the same clip always lands in the same split."""
    h = int(hashlib.sha1(clip_id.encode()).hexdigest()[:8], 16) / 0xFFFFFFFF
    return h < share


def convert(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if shutil.which("ffmpeg"):
        cmd = ["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", str(src)]
        cmd += ["-ac", "1", "-ar", "16000", "-sample_fmt", "s16", str(dst)]
    elif shutil.which("afconvert"):  # macOS
        cmd = ["afconvert", "-f", "WAVE", "-d", "LEI16@16000", "-c", "1", str(src), str(dst)]
    else:
        raise RuntimeError("need ffmpeg (brew install ffmpeg) or macOS afconvert")
    subprocess.run(cmd, check=True)


def merge_manifest(path: Path, new_rows: list[dict]) -> int:
    """Add rows, replacing any existing row with the same clip_id. Returns the total."""
    rows: dict[str, dict] = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                rows[r["clip_id"]] = r
    for r in new_rows:
        rows[r["clip_id"]] = r
    path.write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows.values()), encoding="utf-8"
    )
    return len(rows)


def run(args: argparse.Namespace) -> int:
    prompts = load_prompts(args.prompts)
    planned = plan(args.folder, prompts, numbered=args.numbered, speaker=args.speaker)
    rows = []
    for p in planned:
        dst = Path(args.audio_dir) / p.audio
        print(f"{p.source.name}  ->  {p.audio}   {p.prompt.text}")
        if not args.dry_run:
            convert(p.source, dst)
        rows.append(
            {
                "clip_id": p.clip_id,
                "lane": p.prompt.lane,
                "audio": p.audio,
                "text": p.prompt.text,
                "speaker_id": p.speaker,
                "source": args.source,
                "license": args.license,
                "split": "hidden" if is_hidden(p.clip_id, args.hidden_share) else "public",
            }
        )
    if args.dry_run:
        print(f"\n{len(rows)} files matched. Nothing written (dry run).")
        return 0
    total = merge_manifest(Path(args.manifest), rows)
    hidden = sum(r["split"] == "hidden" for r in rows)
    print(f"\nimported {len(rows)} clips ({hidden} hidden). {args.manifest} now has {total} clips.")
    print("next: listen to the clips and fix any line where the speaker changed the words,")
    print("      then: svbench validate-data")
    return 0


def add_arguments(sp: argparse.ArgumentParser) -> None:
    sp.add_argument("folder", help="folder with the recordings")
    sp.add_argument("--numbered", action="store_true", help="files are numbered in script order")
    sp.add_argument("--speaker", help="speaker id for --numbered, e.g. spk01")
    sp.add_argument("--prompts", default="data/prompts/prompts.csv")
    sp.add_argument("--manifest", default="data/manifest.jsonl")
    sp.add_argument("--audio-dir", default="data/audio")
    sp.add_argument("--hidden-share", type=float, default=0.3)
    sp.add_argument("--source", default="recorded-2026")
    sp.add_argument("--license", default="CC-BY-4.0")
    sp.add_argument("--dry-run", action="store_true", help="show the mapping, change nothing")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    add_arguments(ap)
    raise SystemExit(run(ap.parse_args()))
