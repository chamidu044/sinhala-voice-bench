from svbench import report
from svbench.metrics.errors import Lexicon
from svbench.results import ResultWriter, read_results


def test_report_builds_tables_from_results(tmp_path):
    with ResultWriter("stt", tmp_path) as w:
        for i in range(10):
            w.write(
                service_id="svc-a",
                provider="x",
                mode="stream",
                clip_id=f"c{i}",
                lane="mixed",
                split="public",
                audio="16k",
                reference="මගේ order එක",
                hypothesis="මගේ ඕඩර් එක",
                finalisation_ms=300 + i,
            )
    with ResultWriter("e2e", tmp_path) as w:
        w.write(pipeline_id="p1", kind="greeting", audio="16k", greeting_latency_ms=900)
        for i in range(10):
            w.write(
                pipeline_id="p1",
                kind="turn",
                audio="16k",
                clip_id=f"c{i}",
                lane="si",
                split="public",
                response_latency_ms=1000 + 10 * i,
            )
    md = report.build(
        str(tmp_path),
        lexicon_path="data/lexicon/code_mixed.tsv",
        readme=None,
        configs_dir=None,
        manifest=None,
    )
    assert "Code-mixed" in md and "svc-a" in md
    assert "33.3" in md  # plain WER: 1 of 3 words differs by script
    assert "| 0.0 |" in md  # mixed error rate forgives the script choice
    assert "1045" in md  # p50 latency
    assert (tmp_path / "leaderboard.csv").exists()


def test_report_with_no_results(tmp_path):
    assert "No results yet" in report.build(str(tmp_path), readme=None)


def test_repeats_show_a_range_without_pooling_clips(tmp_path):
    with ResultWriter("stt", tmp_path) as w:
        for rep, hyp in enumerate(["a b c d", "a b c x", "a x c x"]):
            for i in range(4):
                w.write(
                    service_id="svc-r",
                    provider="x",
                    mode="stream",
                    clip_id=f"c{i}",
                    lane="en",
                    split="public",
                    audio="16k",
                    reference="a b c d",
                    hypothesis=hyp,
                    repeat=rep,
                )
    rows = report.stt_table(list(read_results(tmp_path)), Lexicon({}))
    (row,) = rows
    assert row["clips"] == 4  # first pass only, not 12
    assert row["wer"] == 0.0
    assert (row["wer_rep_min"], row["wer_rep_max"], row["repeats"]) == (0.0, 0.5, 3)
    md = report.build(str(tmp_path), readme=None, configs_dir=None, manifest=None)
    assert "0.0-50.0 (3 runs)" in md


def test_report_scores_against_the_corrected_manifest(tmp_path):
    with ResultWriter("stt", tmp_path / "results") as w:
        w.write(
            service_id="svc",
            provider="x",
            mode="stream",
            clip_id="c1",
            lane="en",
            split="public",
            audio="16k",
            reference="there is a cat",
            hypothesis="there was a cat",
        )
    manifest = tmp_path / "manifest.jsonl"
    manifest.write_text(
        '{"clip_id": "c1", "lane": "en", "audio": "en/c1.wav", "text": "there was a cat", '
        '"speaker_id": "s", "source": "x", "license": "x", "split": "public"}\n',
        encoding="utf-8",
    )
    md = report.build(
        str(tmp_path / "results"), readme=None, configs_dir=None, manifest=str(manifest)
    )
    assert "| 0.0 (0.0-0.0) |" in md
