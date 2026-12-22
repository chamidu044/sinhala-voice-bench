"""Build the leaderboard from the raw results files.

The leaderboard is generated, never typed by hand. Run:

    svbench report

It reads every file under results/, keeps the latest run for each service,
scores it, and writes:

* results/leaderboard.md   (also pasted into README.md between the markers)
* results/leaderboard.csv  (for spreadsheets and charts)
"""

from __future__ import annotations

import csv
from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from .dataset import load_manifest
from .metrics.errors import Lexicon, char_alignment, mixed_error_rate, word_alignment
from .metrics.stats import bootstrap_ci, percentile
from .results import read_results

LANE_NAMES = {"si": "Sinhala", "en": "Sri Lankan English", "mixed": "Code-mixed"}
README_START = "<!-- LEADERBOARD:START -->"
README_END = "<!-- LEADERBOARD:END -->"


def _latest_runs(rows: Iterable[dict[str, Any]], key_field: str) -> list[dict[str, Any]]:
    """Keep only the most recent run for each service or pipeline."""
    by_run: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    run_time: dict[tuple[str, str], str] = {}
    for r in rows:
        k = (r.get(key_field, "?"), r["run_id"])
        by_run[k].append(r)
        run_time[k] = max(run_time.get(k, ""), r.get("recorded_at", ""))
    latest: dict[str, tuple[str, str]] = {}
    for (svc, run), t in run_time.items():
        if svc not in latest or t > run_time[latest[svc]]:
            latest[svc] = (svc, run)
    return [r for k in latest.values() for r in by_run[k]]


def _rate_ci(pairs: list[tuple[str, str]], kind: str) -> tuple[float, float, float]:
    align = word_alignment if kind == "word" else char_alignment
    per_clip = [align(r, h) for r, h in pairs]

    def stat(sample) -> float:  # type: ignore[no-untyped-def]
        ref = sum(a.ref_len for a in sample)
        return sum(a.errors for a in sample) / ref if ref else 0.0

    lo, hi = bootstrap_ci(per_clip, stat)
    return stat(per_clip), lo, hi


def _pct(x: float) -> str:
    return f"{x * 100:.1f}"


def stt_table(rows: list[dict[str, Any]], lexicon: Lexicon) -> list[dict[str, Any]]:
    groups: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for r in _latest_runs((r for r in rows if r["bench"] == "stt"), "service_id"):
        groups[(r["lane"], r["service_id"], r["audio"])].append(r)

    out = []
    for (lane, service, audio), all_rs in sorted(groups.items()):
        # Headline numbers and CIs come from the first pass only: repeats of the
        # same clip are not new clips, so pooling them would fake a narrower CI.
        # The other passes only feed the "WER across repeats" range.
        by_rep: dict[int, list[dict[str, Any]]] = defaultdict(list)
        for r in all_rs:
            by_rep[int(r.get("repeat", 0))].append(r)
        rs = by_rep[min(by_rep)]
        ok = [r for r in rs if "error" not in r]
        pairs = [(r["reference"], r.get("hypothesis", "")) for r in ok]
        row: dict[str, Any] = {
            "lane": lane,
            "service": service,
            "audio": audio,
            "clips": len(ok),
            "failed": len(rs) - len(ok),
            "run_id": rs[0]["run_id"],
            "price_usd_per_min": rs[0].get("price_usd_per_min"),
        }
        if pairs:
            w, wlo, whi = _rate_ci(pairs, "word")
            c, clo, chi = _rate_ci(pairs, "char")
            row.update(wer=w, wer_lo=wlo, wer_hi=whi, cer=c, cer_lo=clo, cer_hi=chi)
            if lane == "mixed":
                m = mixed_error_rate([p[0] for p in pairs], [p[1] for p in pairs], lexicon)
                row.update(
                    mixed_error_rate=m.rate,
                    mixed_si_word_error=m.script_rate("si"),
                    mixed_en_word_error=m.script_rate("latin"),
                )
            fin = [r["finalisation_ms"] for r in ok if r.get("finalisation_ms") is not None]
            if fin:
                row["finalisation_p50_ms"] = percentile(fin, 50)
            if len(by_rep) > 1:
                rep_wers = []
                for reps in by_rep.values():
                    rep_pairs = [
                        (r["reference"], r.get("hypothesis", "")) for r in reps if "error" not in r
                    ]
                    if rep_pairs:
                        rep_wers.append(_rate_ci(rep_pairs, "word")[0])
                row.update(
                    repeats=len(by_rep), wer_rep_min=min(rep_wers), wer_rep_max=max(rep_wers)
                )
        out.append(row)
    return out


def tts_table(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for r in _latest_runs((r for r in rows if r["bench"] == "tts"), "service_id"):
        groups[(r["lane"], r["service_id"])].append(r)
    out = []
    for (lane, service), rs in sorted(groups.items()):
        ok = [r for r in rs if "error" not in r]
        row: dict[str, Any] = {
            "lane": lane,
            "service": service,
            "clips": len(ok),
            "failed": len(rs) - len(ok),
        }
        if ok:
            c, lo, hi = _rate_ci([(r["reference"], r.get("hypothesis", "")) for r in ok], "char")
            row.update(
                roundtrip_cer=c,
                roundtrip_cer_lo=lo,
                roundtrip_cer_hi=hi,
                judge=ok[0]["judge_service_id"],
            )
            ttfb = [r["ttfb_ms"] for r in ok if r.get("ttfb_ms") is not None]
            if ttfb:
                row["ttfb_p50_ms"] = percentile(ttfb, 50)
        out.append(row)
    return out


def e2e_table(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for r in _latest_runs((r for r in rows if r["bench"] == "e2e"), "pipeline_id"):
        groups[(r["pipeline_id"], r.get("audio", "16k"))].append(r)
    out = []
    for (pipeline, audio), rs in sorted(groups.items()):
        turns = [r for r in rs if r.get("kind") == "turn"]
        lat = [r["response_latency_ms"] for r in turns if r.get("response_latency_ms") is not None]
        greet = [
            r["greeting_latency_ms"]
            for r in rs
            if r.get("kind") == "greeting" and r.get("greeting_latency_ms")
        ]
        row: dict[str, Any] = {
            "pipeline": pipeline,
            "audio": audio,
            "turns": len(lat),
            "failed": len(turns) - len(lat),
        }
        if lat:
            lo, hi = bootstrap_ci(lat, lambda s: percentile(s, 50))
            row.update(p50_ms=percentile(lat, 50), p50_lo=lo, p50_hi=hi, p95_ms=percentile(lat, 95))
        if greet:
            row["greeting_p50_ms"] = percentile(greet, 50)
        out.append(row)
    return out


def _md_table(headers: list[str], lines: list[list[str]]) -> str:
    out = ["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
    out += ["| " + " | ".join(line) + " |" for line in lines]
    return "\n".join(out)


def to_markdown(stt: list[dict], tts: list[dict], e2e: list[dict]) -> str:
    parts: list[str] = []
    if not (stt or tts or e2e):
        return "_No results yet. Run `svbench stt`, `svbench tts` or `svbench e2e`, then `svbench report`._"

    for lane in ("si", "en", "mixed"):
        rows = sorted(
            (r for r in stt if r["lane"] == lane and "wer" in r),
            key=lambda r: (r["audio"], r["wer"]),
        )
        if not rows:
            continue
        parts.append(f"#### Speech-to-text: {LANE_NAMES[lane]}\n")
        headers = ["Service", "Audio", "WER % (95% CI)", "CER % (95% CI)"]
        if lane == "mixed":
            headers += ["Mixed error %", "Sinhala words %", "English words %"]
        show_repeats = any(r.get("repeats") for r in rows)
        if show_repeats:
            headers += ["WER % across repeats"]
        headers += ["Final transcript p50 (ms)", "Clips", "Failed"]
        lines = []
        for r in rows:
            line = [
                r["service"],
                r["audio"],
                f"{_pct(r['wer'])} ({_pct(r['wer_lo'])}-{_pct(r['wer_hi'])})",
                f"{_pct(r['cer'])} ({_pct(r['cer_lo'])}-{_pct(r['cer_hi'])})",
            ]
            if lane == "mixed":
                line += [
                    _pct(r["mixed_error_rate"]),
                    _pct(r["mixed_si_word_error"]),
                    _pct(r["mixed_en_word_error"]),
                ]
            if show_repeats:
                line.append(
                    f"{_pct(r['wer_rep_min'])}-{_pct(r['wer_rep_max'])} ({r['repeats']} runs)"
                    if r.get("repeats")
                    else "-"
                )
            fin = r.get("finalisation_p50_ms")
            line += [f"{fin:.0f}" if fin is not None else "-", str(r["clips"]), str(r["failed"])]
            lines.append(line)
        parts.append(_md_table(headers, lines) + "\n")

    if e2e:
        parts.append("#### End-to-end response latency (caller-side)\n")
        rows = sorted((r for r in e2e if "p50_ms" in r), key=lambda r: (r["audio"], r["p50_ms"]))
        lines = [
            [
                r["pipeline"],
                r["audio"],
                f"{r['p50_ms']:.0f} ({r['p50_lo']:.0f}-{r['p50_hi']:.0f})",
                f"{r['p95_ms']:.0f}",
                f"{r['greeting_p50_ms']:.0f}" if "greeting_p50_ms" in r else "-",
                str(r["turns"]),
                str(r["failed"]),
            ]
            for r in rows
        ]
        parts.append(
            _md_table(
                [
                    "Pipeline",
                    "Audio",
                    "p50 ms (95% CI)",
                    "p95 ms",
                    "Greeting p50 ms",
                    "Turns",
                    "Failed",
                ],
                lines,
            )
            + "\n"
        )

    if tts:
        parts.append("#### Text-to-speech intelligibility (round trip)\n")
        rows = sorted(
            (r for r in tts if "roundtrip_cer" in r), key=lambda r: (r["lane"], r["roundtrip_cer"])
        )
        lines = [
            [
                r["service"],
                LANE_NAMES[r["lane"]],
                f"{_pct(r['roundtrip_cer'])} ({_pct(r['roundtrip_cer_lo'])}-{_pct(r['roundtrip_cer_hi'])})",
                f"{r['ttfb_p50_ms']:.0f}" if "ttfb_p50_ms" in r else "-",
                r["judge"],
                str(r["clips"]),
            ]
            for r in rows
        ]
        parts.append(
            _md_table(
                [
                    "Voice",
                    "Lane",
                    "Round-trip CER % (95% CI)",
                    "First audio p50 ms",
                    "Judge STT",
                    "Clips",
                ],
                lines,
            )
            + "\n"
        )

    parts.append(
        "_Lower is better everywhere. See docs/methodology.md for how each number is computed._"
    )
    if stt:
        parts.append(
            "_A dash for final transcript time means a batch service: it answers after the "
            "whole clip is uploaded, so there is no live-streaming delay to measure._"
        )
    return "\n".join(parts)


def _write_csv(path: Path, tables: dict[str, list[dict[str, Any]]]) -> None:
    fields: list[str] = ["table"]
    for rows in tables.values():
        for r in rows:
            for k in r:
                if k not in fields:
                    fields.append(k)
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for name, rows in tables.items():
            for r in rows:
                w.writerow({"table": name, **r})


def _active_service_ids(configs_dir: str = "configs") -> set[str]:
    from .registry import load_services

    ids: set[str] = set()
    for kind in ("stt", "tts"):
        folder = Path(configs_dir) / kind
        if folder.exists():
            ids |= {s.id for s in load_services(folder)}
    return ids


def build(
    results_dir: str = "results",
    lexicon_path: str = "data/lexicon/code_mixed.tsv",
    readme: str | None = "README.md",
    configs_dir: str | None = "configs",
    manifest: str | None = "data/manifest.jsonl",
    rules: int = 2,
) -> str:
    from .metrics import normalize_si

    # rules=1 rebuilds the board as first scored, into leaderboard-rules1.*, for comparison.
    normalize_si.SCORING_RULES = rules
    rows = list(read_results(results_dir))
    # Transcripts get corrected after a run (someone listens and fixes a word).
    # Score against the manifest as it is now, so a fix doesn't need a paid re-run.
    if manifest and Path(manifest).exists():
        current = {c.clip_id: c.text for c in load_manifest(manifest)}
        for r in rows:
            if r.get("bench") == "stt" and r.get("clip_id") in current:
                r["reference"] = current[r["clip_id"]]
    # Only show services that are still enabled in configs/. A renamed or
    # disabled service keeps its old results on disk, but drops off the board.
    active = _active_service_ids(configs_dir) if configs_dir else set()
    if active:
        rows = [
            r for r in rows if r["bench"] not in ("stt", "tts") or r.get("service_id") in active
        ]
    lex = Lexicon.from_tsv(lexicon_path) if Path(lexicon_path).exists() else Lexicon()
    stt, tts, e2e = stt_table(rows, lex), tts_table(rows), e2e_table(rows)
    md = to_markdown(stt, tts, e2e)

    out = Path(results_dir)
    out.mkdir(parents=True, exist_ok=True)
    name = "leaderboard" if rules >= 2 else f"leaderboard-rules{rules}"
    (out / f"{name}.md").write_text(md + "\n", encoding="utf-8")
    _write_csv(out / f"{name}.csv", {"stt": stt, "tts": tts, "e2e": e2e})

    if readme and rules >= 2 and Path(readme).exists():
        text = Path(readme).read_text(encoding="utf-8")
        if README_START in text and README_END in text:
            head, rest = text.split(README_START, 1)
            _, tail = rest.split(README_END, 1)
            Path(readme).write_text(
                f"{head}{README_START}\n{md}\n{README_END}{tail}", encoding="utf-8"
            )
    return md
